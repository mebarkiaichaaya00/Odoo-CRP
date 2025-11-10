from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date

class Commission(models.Model):
    _name = 'recours.commission'
    _description = 'Commission'
    _rec_name = "ref"

    ref = fields.Char(string='Ref', required=True)
    date_debut = fields.Date(string='Date Début', required=True)
    date_fin = fields.Date(string='Date Fin')
    type = fields.Selection([
        ('l', 'Locale'),
        ('n', 'Nationale')
    ], string="Type", compute="_compute_type")

    def _compute_type(self):
        for record in self:
            user_company_name = self.env.user.company_id.name
            if user_company_name == 'Siège':
                record.type = 'n'
            else:
                record.type = 'l'

                # Relations
    agence_id = fields.Many2one('res.company', string="Agence", required=True)
    membre_ids = fields.Many2many('recours.membre', string="Membres", required=True)

    _sql_constraints = [
        ('ref_unique', 'unique(ref)', 'La référence doit être unique.'),
    ]

    @api.onchange('date_debut')
    def _onchange_date_debut(self):
        if self.date_debut and not self.date_fin:
            self.date_fin = self.date_debut.replace(year=self.date_debut.year + 3)

    @api.constrains('membre_ids')
    def _check_commission_date(self):
        """Vérifie si la commission est terminée avant de modifier les membres."""
        for record in self:
            if record.date_fin and record.date_fin < date.today():
                raise ValidationError("Impossible de modifier les membres d'une commission terminée.")

    reunion_ids = fields.One2many('recours.reunion', 'commission_id', string='Réunions')

    def unlink(self):
        for record in self:
            if record.reunion_ids:
                raise ValidationError("Impossible de supprimer une commission ayant des réunions liées.")
            record.membre_ids = [(5, 0, 0)]  # (5,0,0) vide proprement un Many2many
            return super(Commission, self).unlink()

    @api.constrains('date_debut', 'date_fin')
    def _check_dates_with_reunions(self):
        for record in self:
            for reunion in record.reunion_ids:
                if reunion.date:
                    if not (record.date_debut <= reunion.date <= record.date_fin):
                        raise ValidationError(
                            f"La date de la réunion ({reunion.date}) doit être "
                            f"comprise entre la date de début ({record.date_debut}) "
                            f"et la date de fin ({record.date_fin}) de la commission."
                        )

    @api.constrains('membre_ids')
    def _check_membre_ids_count(self):
        for record in self:
            if len(record.membre_ids) != 5:
                raise ValidationError("Le nombre de membres doit être exactement égal à 5.")

    # Verify dates
    @api.constrains('date_debut', 'date_fin')
    def _check_dates(self):
        for record in self:
            if record.date_debut and record.date_fin and record.date_debut >= record.date_fin:
                raise ValidationError("La Date début doit être strictement inférieure à la Date fin.")

    #pas deux commissions actives dans la même agence en même temps
    @api.constrains('date_debut', 'date_fin', 'agence_id')
    def _check_unique_commission_per_agency(self):
        """
        Vérifie qu'on ne peut pas créer une nouvelle commission dans la même agence
        sauf si la date de fin de la dernière commission est dépassée.
        """
        for record in self:
            today = date.today()
            existing_commissions = self.env['recours.commission'].search([
                ('agence_id', '=', record.agence_id.id),
                ('id', '!=', record.id),  # Exclure l'enregistrement en cours de modification
                ('date_fin', '>=', today)  # Vérifier si la date de fin n'est pas dépassée
            ])
            if existing_commissions:
                raise ValidationError(
                    "Une commission est déjà active dans cette agence. Vous ne pouvez pas en créer une nouvelle "
                    "tant que la commission actuelle n'est pas terminée (date fin dépassée)."
                )

            existing_commissions = self.env['recours.commission'].search([
                ('agence_id', '=', record.agence_id.id),
                ('id', '!=', record.id),  # Exclure l'enregistrement en cours de modification
                ('date_fin', '>=', record.date_debut)  # Vérifier si la date de fin n'est pas dépassée
            ])
            if existing_commissions:
                raise ValidationError(
                    "La date du début de la nouvelle commission doit etre strictement "
                    "supérieur à la date de fin de la dernière commission."
                )

    #une commission ne puisse contenir qu'un seul président
    @api.constrains('membre_ids')
    def _check_unique_president(self):
        """
        Vérifie qu'une commission ne peut contenir qu'un seul président.
        """
        for record in self:
            # Compter le nombre de présidents dans la liste des membres
            presidents = record.membre_ids.filtered(lambda m: m.profile == 'presL' or m.profile == 'presN')

            if len(presidents) > 1:
                raise ValidationError(
                    "Une commission ne peut avoir qu'un seul président. Actuellement, %s %s est déjà président."
                    % (presidents[0].nom, presidents[0].prenom)
                )

    # Limiter le nombre de membres d'une commission à 5
    @api.constrains('membre_ids')
    def _check_max_members(self):
        """
        Vérifie qu'une commission ne peut contenir au maximum que 5 membres.
        """
        for record in self:
            if len(record.membre_ids) > 5:
                raise ValidationError("Une commission ne peut contenir que 5 membres au maximum.")

    @api.onchange('membre_ids')
    def _onchange_membre_ids(self):
        """ Désactive un membre s'il est retiré d'une commission active """
        for record in self:
            # Trouver les membres qui ne sont plus dans la commission
            anciens_membres = self.env['recours.membre'].search([
                ('commission_ids', 'in', record.id),
                ('id', 'not in', record.membre_ids.ids),
            ])
            for membre in anciens_membres:
                # Vérifier si le membre appartient toujours à une autre commission active
                #autres_commissions_actives = membre.commission_ids.filtered(lambda c: c.date_fin >= today)
                #if not autres_commissions_actives:
                membre.actif = False

