from odoo import models, fields, api
from odoo.exceptions import ValidationError

class Decision(models.Model):
    _name = 'recours.decision'
    _description = 'Décision'

    state = fields.Selection([
        ('accepte', 'Accepté'),
        ('refuse', 'Refusé')
    ], string='Décision', required=True)
    texte = fields.Text(string='Texte', required=True)

    # Relations
    recours_id = fields.Many2one('recours.recours', string='Recours')
    loi_ids = fields.Many2many('recours.loi', string='Lois Concernées')
    #notification_id = fields.Many2one('recours.notification', string='Notification')

    lois_affichage = fields.Char(string='Text Lois', compute='_compute_lois_affichage')

    # affichage du lois
    @api.depends('loi_ids')
    def _compute_lois_affichage(self):
        for rec in self:
            if rec.loi_ids:
                textes = []
                for loi in rec.loi_ids:
                    texte = f"المادة {loi.name} المؤرخ في {loi.date} المتعلق ب {loi.contenu}"
                    textes.append(texte)
                rec.lois_affichage = " و ".join(textes)
            else:
                rec.lois_affichage = ""

    def unlink(self):
        for decision in self:
            recours = decision.recours_id
            if recours and recours.personnel_id and recours.decision_ids and decision.id == recours.decision_ids.sorted('id')[0].id:
                raise ValidationError("Vous ne pouvez pas supprimer la première décision.")
        return super().unlink()
