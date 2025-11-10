from odoo import models, fields, api
import re
from odoo.exceptions import ValidationError

import secrets


class AgenceHerite(models.Model):
    _inherit = 'res.company'

    # Relations avec d'autres modèles
    personnel_ids = fields.One2many('hr.employee', 'agence_id', string="Employés")
    assure_ids = fields.One2many('recours.assure', 'agence_id', string="Assurés")
    commission_ids = fields.One2many('recours.commission', 'agence_id', string="Commissions")

    # Verifier format d'email
    @api.constrains('email')
    def _check_email_format(self):
        """ Vérifie que l'email a un format valide """
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        for record in self:
            if record.email and not re.match(email_regex, record.email):
                raise ValidationError("L'adresse email saisie n'est pas valide. Veuillez entrer un email correct.")

    # Confirmer l'email
    confirmation_token = fields.Char(string="Token de confirmation", readonly=True)
    email_confirmed = fields.Boolean(string="Email Confirmé", default=False)

    def generate_confirmation_token(self):
        """ Génère un token unique pour la confirmation de l'email """
        self.confirmation_token = secrets.token_urlsafe(16) #mebarkiaichaaya03@gmail.com

    def send_confirmation_email(self):
        """ Envoie un email de confirmation à l'adresse email de l'agence """
        self.ensure_one()
        if not self.email:
            raise ValidationError("L'agence n'a pas d'adresse email.")

        # Générer un token unique
        self.generate_confirmation_token()

        # Construire le lien de confirmation
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        confirmation_link = f"{base_url}/confirm_email?token={self.confirmation_token}"

        # Construire et envoyer l'email
        template = self.env.ref('gestion_recours.email_template_confirmation')
        template.sudo().with_context(confirmation_link=confirmation_link).send_mail(self.id, force_send=True)

        return True