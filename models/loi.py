from odoo import models, fields

class Loi(models.Model):
    _name = 'recours.loi'
    _description = 'Loi'
    _rec_name="date"

    date = fields.Date(string='Date de de la loi', required=True)
    name = fields.Text(string='Loi', required=True)
    contenu = fields.Text(string='Contenu de la loi', required=True)