from odoo import models, fields, api, exceptions
from odoo.exceptions import ValidationError
from datetime import date
import smtplib
from email.message import EmailMessage
from odoo.exceptions import UserError
import datetime

import logging

_logger = logging.getLogger(__name__)

class Reunion(models.Model):
    _name = 'recours.reunion'
    _description = 'Réunion'
    _rec_name = "date"
    _inherit = ["mail.thread", "mail.activity.mixin"]  # Pour activer les activités

    arret_ministeriel = fields.Char(string='Arret ministeriel')
    date = fields.Date(string='Date', required=True)
    heur = fields.Integer(string="HH", help="Format HH", required=True)
    minute = fields.Integer(string="MM", help="Format MM", required=True)
    heure = fields.Char(string="Heure", compute="_compute_heure_complete")

    @api.model
    def create(self, vals):
        record = super().create(vals)  # Appelle la méthode create d'Odoo pour créer l'enregistrement
        # Ta fonction personnalisée ici
        record.envoyer_convocation(subject="Réunion du CRLPQ")
        return record

    def write(self, vals):
        result = super().write(vals)
        #for record in self:
            #record.envoyer_convocation(subject="Mise à jour du Réunion du CRLPQ")
        return result


    def envoyer_convocation(self, subject):
        email_address = "cnrrecours@gmail.com"
        email_password = "bpdh rpji cziy hvoz"

        for membre in self.membre_ids:
            if membre.email:
                try:
                    # Création du message par membre
                    msg = EmailMessage()
                    msg['Subject'] = "Réunion du CRLPQ"
                    msg['From'] = email_address
                    msg['To'] = membre.email
                    # Formatage sécurisé de la date
                    date_str = self.date.strftime('%d/%m/%Y') if hasattr(self.date, 'strftime') else str(self.date)
                    heure_str = self.heure.strftime('%H:%M') if hasattr(self.heure, 'strftime') else str(self.heure)

                    msg.set_content(f"La réunion sera le {date_str} à {heure_str}.")

                    # Envoi via Gmail (SMTP)
                    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
                        smtp.login(email_address, email_password)
                        smtp.send_message(msg)

                    print(f"Email envoyé avec succès à {membre.email} !")

                except smtplib.SMTPRecipientsRefused:
                    _logger.warning(f"Adresse e-mail invalide pour : {membre.email}")
                except Exception as e:
                    _logger.error(f"Erreur lors de l’envoi à {membre.email} : {e}")
        return True

    @api.depends('heur', 'minute')
    def _compute_heure_complete(self):
        for record in self:
            if record.heur is not None and record.minute is not None:
                record.heure = f"{record.heur:02d}:{record.minute:02d}"
            else:
                record.heure = ""

    @api.constrains('heur', 'minute')
    def _check_heure_minute(self):
        for record in self:
            if not (0 <= record.heur <= 23):
                raise ValidationError("L'heure (HH) doit être entre 0 et 23.")
            if not (0 <= record.minute <= 59):
                raise ValidationError("Les minutes (MM) doivent être entre 0 et 59.")

    state = fields.Selection([
        ('pas_commencer', 'Pas commencer'),
        ('en_cours', 'En cours'),
        ('termine', 'Terminée'),
    ], string='State', default='pas_commencer')

    # Relations
    recours_ids = fields.Many2many('recours.recours', string="Recours", required=True, )

    commission_id = fields.Many2one('recours.commission', string='Commission', required=True)

    commission_ref = fields.Char(
        string="Référence Commission",
        related="commission_id.ref",
        store=True, readonly=True
    )

    membre_ids = fields.Many2many('recours.membre', compute="_compute_membres", store=True)

    @api.depends('commission_id')
    def _compute_membres(self):
        for record in self:
            record.membre_ids = record.commission_id.membre_ids

    # date reunion <= date commission selectionée
    @api.constrains('date', 'commission_id')
    def _check_date_reunion(self):
        for record in self:
            if record.commission_id and record.date >= record.commission_id.date_fin:
                raise ValidationError(
                    "La date de la réunion doit être inférieure à la date de fin de la commission sélectionnée.")

    # modifier recours state vers pret
    @api.onchange('recours_ids')
    def _onchange_recours_ids_(self):
        for record in self:
            # Trouver les recours qui ne sont plus dans la réunion
            anciens_recours = self.env['recours.recours'].search([
                #('reunion_ids', 'in', record.id),
                ('id', 'not in', record.recours_ids.ids),
            ])
            for recours in anciens_recours:
                if recours.state == 'selectionne':
                    recours.state = 'pret'
                elif recours.state == 'selectionneN':
                    recours.state = 'pretN'

    @api.onchange('recours_ids')
    def _onchange_bloquer_modif_recours(self):
        for record in self:
            if record.state != 'pas_commencer':
                raise ValidationError(
                    "Vous ne pouvez modifier les recours que si la réunion est à l'état 'Pas commencer'.")

    # le nombre de recours sélectionnés dans une réunion ne dépasse jamais 20
    @api.constrains('recours_ids')
    def _check_recours_limit(self):
        for record in self:
            if len(record.recours_ids) > 20:
                raise ValidationError("Une réunion ne peut pas contenir plus de 20 recours.")

    # la date de la réunion est toujours supérieure ou égale à aujourd'hui
    @api.constrains('date')
    def _check_date_reunion(self):
        today = date.today()
        for record in self:
            if record.date < today:
                raise ValidationError("La date de la réunion doit être supérieure ou égale à la date d'aujourd'hui.")


    # pas 2 reunions au mm temps
    @api.constrains('state', 'commission_id')
    def _check_unique_reunion_en_cours(self):
        for record in self:
            if record.state == 'en_cours':
                # Vérifier s'il existe déjà une réunion en cours pour cette commission
                reunion_en_cours = self.env['recours.reunion'].search([
                    ('commission_id', '=', record.commission_id.id),
                    ('state', '=', 'en_cours'),
                    ('id', '!=', record.id)  # Exclure la réunion actuelle en cours de modification
                ])
                if reunion_en_cours:
                    raise ValidationError("Il ne peut pas y avoir deux réunions en cours pour la même commission.")

    # empêcher l'ajout de recours si l'état de la réunion n'est pas "pas_commencer"
    @api.onchange('recours_ids')
    def _onchange_ajout_recours(self):
        for record in self:
            if record.state != 'pas_commencer':  # Vérifier que la réunion n'est pas en "pas_commencer"
                anciens_recours = self.env['recours.recours'].search([
                    ('reunion_ids', 'in', record.id),
                    ('id', 'not in', record.recours_ids.ids),
                ])
                nouveaux_recours = record.recours_ids - anciens_recours  # Comparer les nouveaux ajouts

                if nouveaux_recours:  # Si des nouveaux recours sont ajoutés, lever une erreur
                    raise ValidationError(
                        "Vous ne pouvez ajouter des recours que si la réunion est à l'état 'Pas commencer'.")

    # changer state pas_commencer ==> commencer
    def action_commencer_reunion(self):
        """Passe l'état du recours à 'pret'."""
        for record in self:
            if record.date != date.today():
                raise ValidationError(
                    "La réunion ne peut pas commencer si la date de la réunion n'est pas aujourd'hui.")

            record.state = 'en_cours'
            for recours in record.recours_ids:
                recours.state = 'en_cours'
            record.present_ids = [(5, 0, 0)]  # Vider la liste des présents

    def action_commencer_reunionN(self):
        """Passe l'état du recours à 'pret'."""
        for record in self:
            if record.date != date.today():
                raise ValidationError(
                    "La réunion ne peut pas commencer si la date de la réunion n'est pas aujourd'hui.")

            record.state = 'en_cours'
            for recours in record.recours_ids:
                recours.state = 'en_coursN'
            record.present_ids = [(5, 0, 0)]  # Vider la liste des présents

    # changer state en_cours ==> pas_commener
    def action_annuler_commencer(self):
        """Passe l'état du recours à 'pret'."""
        for record in self:
            for recours in record.recours_ids:
                if len(recours.decision_ids) == 1:
                    raise exceptions.UserError(
                        "Impossible de changer l'état de la réunion : un des recours a déjà une décision."
                    )

            record.state = 'pas_commencer'
            for r in record.recours_ids:
                r.state = 'selectionne'

    # changer state en_cours ==> pas_commener
    def action_annuler_commencerN(self):
        """Passe l'état du recours à 'pret'."""
        for record in self:
            for recours in record.recours_ids:
                if len(recours.decision_ids) == 2:
                    raise exceptions.UserError(
                        "Impossible de changer l'état de la réunion : un des recours a déjà une décision."
                    )

            record.state = 'pas_commencer'
            for r in record.recours_ids:
                r.state = 'selectionneN'


    # # changer state termine ==> en_cours
    # def action_annuler_termine(self):
    #     for record in self:
    #         record.state = 'en_cours'
    #         for recours in record.recours_ids:
    #             if recours.state == "traite":
    #                 recours.state = 'en_cours'
    #             else:
    #                 recours.state = 'en_coursN'


    def action_terminer_reunion(self):
        """ Vérifie les recours sans décision avant de terminer la réunion """
        for rec in self:
            recours_sans_decision = rec.recours_ids.filtered(lambda r: not r.decision_ids)
            recours_avec_decision = rec.recours_ids - recours_sans_decision

            # Mettre à jour les états des recours
            recours_sans_decision.write({'state': 'pret'})
            recours_avec_decision.write({'state': 'traite', 'reunion_id': rec.id})

            # Désélectionner les recours sans décision
            rec.recours_ids = [(3, r.id) for r in recours_sans_decision]

            # Mettre l'état de la réunion à terminé
            rec.state = 'termine'

    def action_terminer_reunionN(self):
        """ Vérifie les recours sans décision avant de terminer la réunion """
        for rec in self:
            recours_sans_decision = rec.recours_ids.filtered(lambda r: not r.decision_state_nationale)
            recours_avec_decision = rec.recours_ids - recours_sans_decision

            # Mettre à jour les états des recours
            recours_sans_decision.write({'state': 'pretN'})
            recours_avec_decision.write({'state': 'traiteN'})

            # Désélectionner les recours sans décision
            rec.recours_ids = [(3, r.id) for r in recours_sans_decision]

            # Mettre l'état de la réunion à terminé
            rec.state = 'termine'

    # la présence des membres
    present_ids = fields.Many2many(
        'recours.membre',
        'recours_reunion_present_rel',  # nom de la table relationnelle
        'reunion_id',  # colonne id réunion
        'membre_id',  # colonne id membre
        string="Membres Présents"
    )

    def unlink(self):
        for record in self:
            if record.state == 'termine':
                raise UserError("Impossible de supprimer une réunion déjà terminée.")
            if record.state == 'en_cours':
                raise UserError("Impossible de supprimer une réunion déjà en_cours.")
            # Remettre les recours à l'état 'pret'
            if record.recours_ids:
                record.recours_ids.write({'state': 'pret'})
            return super(Reunion, self).unlink()