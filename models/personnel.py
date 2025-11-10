from odoo import models, fields, api
import re
from odoo.exceptions import ValidationError


class Personnel(models.Model):
    _inherit = 'hr.employee'

    user_id = fields.Many2one('res.users', string="Compte Utilisateur")
    agence_id = fields.Many2one('res.company', string="Agence", required=True)
    profile = fields.Selection([
        ('secrt', 'Secrétaire CRLPQ'),
        ('direct', 'Directeur'),
        ('secrtN', 'Secrétaire CRNPQ'),
    ], string="Profil", required=True)

    @api.constrains('profile')
    def _check_profile_modification(self):
        for record in self:
            if record.recours_ids:
                raise ValidationError(
                    "Impossible de modifier le profil car ce directeur a contesté quelques décisions."
                )

    password = fields.Char(string="Mot de passe",
                           help="Mot de passe pour le compte utilisateur",
                           required=True)

    @api.constrains('work_email')
    def _check_email_format(self):
        email_regex = r'^[\w\.-]+@[\w\.-]+\.\w+$'
        for record in self:
            if record.work_email and not re.match(email_regex, record.work_email):
                raise ValidationError(f"L'adresse e-mail '{record.work_email}' n'est pas valide.")

    recours_ids = fields.One2many('recours.recours', 'personnel_id', string='Recours')

    def _get_group_id(self, profile):
        """Retourne l'ID du groupe correspondant au profil"""
        group_mapping = {
            'secrt': 'group_secretaire_new',
            'direct': 'group_directeur',
            'secrtN': 'group_secretaire_national',
            'presL': 'group_presidentL',
            'presN': 'group_presidentN',
        }
        group_xml_id = group_mapping.get(profile)
        if group_xml_id:
            return self.env.ref(f'gestion_recours.{group_xml_id}').id  # Remplace "module_name" par le nom de ton module
        return False

    @api.model
    def create(self, vals):

        # Définir le groupe d'utilisateur interne
        groupe_internal = self.env.ref('base.group_user', raise_if_not_found=False)

        # Créer un utilisateur si un email est fourni
        if vals.get('work_email'):

            user_vals = {
                'name': vals.get('name'),
                'login': vals.get('work_email'),
                'password': vals.get('password'),
                'groups_id': [(6, 0, [self._get_group_id(vals.get('profile'))]), (4, groupe_internal.id)],
            }
            user = self.env['res.users'].create(user_vals)
            vals['user_id'] = user.id

        # Appeler la méthode de création standard après avoir ajouté le user_id
        return super(Personnel, self).create(vals)

    # @api.constrains('profile')
    # def _check_unique_profile(self):
    #     """Vérifie s'il existe déjà un employé actif avec ce profil dans la même entreprise du créateur (utilisateur connecté)."""
    #     for record in self:
    #         # Récupérer la société de l'utilisateur connecté
    #         creator_company = self.env.user.company_id  # Société de l'utilisateur connecté
    #         #print(creator_company.id)
    #
    #         # Recherche d'un employé actif ayant le même profil dans la même entreprise
    #         existing_user = self.env['hr.employee'].search([
    #             ('profile', '=', record.profile),
    #             ('active', '=', True),
    #             ('agence_id', '=', creator_company.id)  # Vérifie si l'employé est dans la même entreprise
    #         ], limit=1)
    #
    #         print(existing_user)
    #
    #         if existing_user:
    #             raise ValidationError(
    #                 f"Un employé avec le profil '{dict(self._fields['profile'].selection).get(record.profile)}' "
    #                 f"est déjà actif dans la même entreprise de l'utilisateur créateur.")

    # Verify phone number
    @api.constrains('mobile_phone')
    def _check_phone_number(self):
        """ Vérifie que le numéro de téléphone commence par 06, 05 ou 07 et contient 10 chiffres """
        phone_pattern = re.compile(r'^(06|05|07)[0-9]{8}$')  # Regex pour 06, 05, 07 + 8 chiffres
        for record in self:
            if record.mobile_phone and not phone_pattern.match(record.mobile_phone):
                raise ValidationError(
                    "Le numéro de téléphone doit commencer par 06, 05 ou 07 et contenir 10 chiffres (ex: 0654123456).")

    def write(self, vals):
        res = super(Personnel, self).write(vals)  # d'abord écrire sur Personnel

        for per in self:
            # On crée un dictionnaire pour les mises à jour sur user_id
            updates = {}

            # Si l'email a changé
            if 'work_email' in vals:
                updates['login'] = per.work_email

            # Si le mot de passe a changé
            if 'password' in vals:
                updates['password'] = vals['password']

            # Si le nom a changé
            if 'name' in vals:
                updates['name'] = per.name

            # Si le profil a changé, mettre à jour le groupe de l'utilisateur
            if 'profile' in vals:
                group_id = self._get_group_id(per.profile)
                if group_id:
                    updates['groups_id'] = [(6, 0, [group_id, per.env.ref('base.group_user').id])]

            # Si des mises à jour existent pour user_id et si user_id est valide
            if updates and per.user_id:
                try:
                    # Vérifier si user_id est actif
                    if per.user_id.active:
                        per.user_id.sudo().write(updates)  # Mise à jour de user_id
                except Exception as e:
                    print(e)
                   # _logger.error(f"Erreur lors de la mise à jour de l'utilisateur : {e}")

        return res

    def unlink(self):
        for per in self:
            if per.user_id:
                per.user_id.active = False    # Supprimer d'abord l'utilisateur lié
            per.active = False
        return True

