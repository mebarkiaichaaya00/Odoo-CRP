from odoo import models, fields, api
import re
from odoo.exceptions import ValidationError
from datetime import date
from datetime import datetime

class Membre(models.Model):
    _name = 'recours.membre'
    _description = 'Membre'
    _rec_name = "nom"

    nom = fields.Char(string='Nom', required=True)
    prenom = fields.Char(string='Prénom', required=True)
    date_naissance = fields.Date(string='Date de Naissance', required=True)
    adresse = fields.Char(string='Adresse')
    phone = fields.Char(string='Numéro de Téléphone', required=True)
    email = fields.Char(string='Email', required=True, email=True)
    password = fields.Char(string='Mot de Passe', required=True, password=True)
    profile = fields.Selection([
        ('presL', 'Président CRLPQ'),
        ('presN', 'Président CRNPQ'),
        ('membre', 'Membre')],
                              string='Profil')

    commission_ids = fields.Many2many('recours.commission', string="Commissions")

    @api.constrains('date_naissance')
    def _check_date_naissance(self):
        for record in self:
            if record.date_naissance >= date.today():
                raise ValidationError("La date de naissance doit être strictement inférieure à la date d'aujourd'hui.")


    @api.constrains('profile')
    def _check_profile_modification(self):
        for record in self:
            if record.actif:
                raise ValidationError(
                    "Impossible de modifier le profil car ce membre fait partie d'une commission active."
                )

    actif = fields.Boolean(string="Actif", default=False, compute="_compute_actif", store=True)


    # Contraints
    _sql_constraints = [
        ('unique_email', 'unique(email)', 'Cet email est déjà utilisé !'),
    ]

    @api.constrains('email')
    def _check_email_format(self):
        email_regex = r'^[\w\.-]+@[\w\.-]+\.\w+$'
        for record in self:
            if record.email and not re.match(email_regex, record.email):
                raise ValidationError(f"L'adresse e-mail '{record.email}' n'est pas valide.")

    # Detecter la valeur du champs actif
    @api.depends('commission_ids.date_fin')
    def _compute_actif(self):
        """
        Met à jour le champ 'actif' :
        - True si le membre appartient à une commission active (date_fin >= aujourd'hui)
        - False sinon
        """
        today = date.today()
        for membre in self:
            membre.actif = any(commission.date_fin >= today for commission in membre.commission_ids)

    # Verify phone number format
    @api.constrains('phone')
    def _check_phone_number(self):
        """ Vérifie que le numéro de téléphone commence par 06, 05 ou 07 et contient 10 chiffres """
        phone_pattern = re.compile(r'^(06|05|07)[0-9]{8}$')  # Regex pour 06, 05, 07 + 8 chiffres
        for record in self:
            if record.phone and not phone_pattern.match(record.phone):
                raise ValidationError(
                    "Le numéro de téléphone doit commencer par 06, 05 ou 07 et contenir 10 chiffres (ex: 0654123456).")

    # Relations
    user_id = fields.Many2one('res.users', string="Compte Utilisateur")

    def _get_group_id(self, profile):
        """Retourne l'ID du groupe correspondant au profil"""
        group_mapping = {
            'presL': 'group_presidentL',
            'presN': 'group_presidentN',
            'membre': 'group_membre',
        }
        group_xml_id = group_mapping.get(profile)
        if group_xml_id:
            return self.env.ref(f'gestion_recours.{group_xml_id}').id
        return False

    @api.model
    def create(self, vals):
        groupe_internal = self.env.ref('base.group_user', raise_if_not_found=False)  # Groupe Internal User
        """Créer automatiquement un compte utilisateur lors de la création d'un membre."""
        if vals.get('email'):
            user_vals = {
                'name': vals.get('nom') + ' ' + vals.get('prenom'),
                'login': vals.get('email'),
                'password': vals.get('password'),
                'groups_id': [(6, 0, [self._get_group_id(vals.get('profile'))]), (4, groupe_internal.id)],
                # Ajoute le groupe selon le profil
            }
            user = self.env['res.users'].create(user_vals)
            vals['user_id'] = user.id

        return super(Membre, self).create(vals)

    def write(self, vals):
        membre = super(Membre, self).write(vals)  # d'abord écrire sur Personnel

        for mm in self:
            # On crée un dictionnaire pour les mises à jour sur user_id
            updates = {}

            # Si l'email a changé
            if 'email' in vals:
                updates['login'] = mm.email

            # Si le mot de passe a changé
            if 'password' in vals:
                updates['password'] = vals['password']

            # Si le nom a changé
            if 'name' in vals:
                updates['name'] = mm.name + " " + mm.prenom

            # Si le profil a changé, mettre à jour le groupe de l'utilisateur
            if 'profile' in vals:
                group_id = self._get_group_id(mm.profile)
                if group_id:
                    updates['groups_id'] = [(6, 0, [group_id, mm.env.ref('base.group_user').id])]

            # Si des mises à jour existent pour user_id et si user_id est valide
            if updates and mm.user_id:
                try:
                    # Vérifier si user_id est actif
                    if mm.user_id.active:
                        mm.user_id.sudo().write(updates)  # Mise à jour de user_id
                except Exception as e:
                    print(e)

        return membre

    active_compte = fields.Boolean("Compte", default=True)

    def unlink(self):
        for mm in self:
            if mm.user_id:
                mm.user_id.active = False    # Supprimer d'abord l'utilisateur lié
            mm.active_compte = False
        return True