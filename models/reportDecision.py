from odoo import models, api

class ReportDecision(models.AbstractModel):
    _name = 'report.gestion_recours.fiche_decision'
    _description = 'Fiche Decision Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        recours_id = data.get('recours_id')
        reunion_id = data.get('reunion_id')
        agence_nom = data.get('agence_nom')
        assure_nom = data.get('assure_nom')
        assure_id = data.get('assure_id')
        recours_date = data.get('recours_date')
        recours_objet = data.get('recours_objet')
        reunion_date = data.get('reunion_date')
        decision = data.get('decision')
        decision_texte = data.get('decision_texte')
        lois_affichage = data.get('lois_affichage')
        annee = data.get('annee')
        date_aujourdhui = data.get('date_aujourdhui')

        return {
            'doc_ids': docids,
            'doc_model': 'recours.decision',
            'reunion_id': reunion_id,
            'annee': annee,
            'date_aujourdhui': date_aujourdhui,
            'agence_nom': agence_nom,
            'assure_nom': assure_nom,
            'assure_id': assure_id,
            'recours_date': recours_date,
            'recours_objet': recours_objet,
            'reunion_date': reunion_date,
            'decision': decision,
            'decision_texte': decision_texte,
            'lois_affichage': lois_affichage,
        }
