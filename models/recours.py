from odoo import models, fields, api
from datetime import date
from odoo.exceptions import ValidationError
from datetime import datetime, timedelta
import logging

import smtplib
from email.message import EmailMessage

_logger = logging.getLogger(__name__)


class Recours(models.Model):
    _name = 'recours.recours'
    _description = 'Recours'
    _rec_name = "date"

    objet = fields.Text(string='Objet', required=True)
    date = fields.Date(string='Date', required=True)
    objetN = fields.Text(string='Objet', required=True)
    dateN = fields.Date(string='Date', required=True)
    state = fields.Selection([
        ('init', 'Etat initiale'),
        ('pret', 'Prét pour traité'),
        ('selectionne', 'Séléctionné pour traiter'),
        ('en_cours', 'En cours'),
        ('traite', 'Traité'),
        ('initN', 'Etat initiale nationale'),
        ('pretN', 'Prét pour traité nationale'),
        ('selectionneN', 'Séléctionné pour traiter nationale'),
        ('en_coursN', 'En cours nationale'),
        ('traiteN', 'Trité au niveau national'),
    ], string='State', default='init', compute="_compute_state", store=True)

    @api.depends('reunion_ids.date')
    def _compute_state(self):
        # today = date.today()
        # for r in self:
        #     if any(reunion.date >= today for reunion in r.reunion_ids):
        #         r.state = 'selectionne'
        today = date.today()
        for r in self:
            # Vérifie s'il existe une réunion avec date >= aujourd'hui
            future_reunions = r.reunion_ids.filtered(lambda reunion: reunion.date >= today)

            if future_reunions:
                if r._origin.state == 'pret':
                    r.state = 'selectionne'
                elif r._origin.state == 'pretN':
                    r.state = 'selectionneN'

    # Relations
    assure_id = fields.Many2one('recours.assure', string='Assuré', required=True)
    piece_ids = fields.One2many('recours.piece', 'recours_id', string='Pièces')
    decision_ids = fields.One2many('recours.decision', 'recours_id', string='Décisions')

    decision_count = fields.Integer(string="Nombre de décisions", compute="_compute_decision_count")

    @api.depends('decision_ids')
    def _compute_decision_count(self):
        for rec in self:
            rec.decision_count = len(rec.decision_ids)

    # changer l'etat init ==> pret
    def action_valider_recours(self):
        """Passe l'état du recours à 'pret'."""
        for record in self:
            record.state = 'pret'

    # annuler validation
    def action_annuler_validation(self):
        """Passe l'état du recours à 'init'."""
        for record in self:
            record.state = 'init'

    # changer l'etat initN ==> pretN
    def action_valider_recoursN(self):
        """Passe l'état du recours à 'pret'."""
        for record in self:
            record.state = 'pretN'

    # annuler validation
    def action_annuler_validationN(self):
        """Passe l'état du recours à 'init'."""
        for record in self:
            record.state = 'initN'

    reunion_ids = fields.Many2many('recours.reunion', string="Réunions")
    reunion_id = fields.Integer("premiere reunion")

    num_ss = fields.Char(related="assure_id.num_ss", string="Numéro SS", store=True, readonly=True)
    nom = fields.Char(related="assure_id.nom", store=True, string='Nom', readonly=True)
    prenom = fields.Char(string='Prénom', related="assure_id.prenom", store=True, readonly=True)
    date_naissance = fields.Date(string='Date de Naissance', related="assure_id.date_naissance", store=True,
                                 readonly=True)
    phone = fields.Char(string='Numéro de Téléphone', related="assure_id.phone", store=True, readonly=True)
    email = fields.Char(string='Email', related="assure_id.email", store=True, readonly=True)
    genre = fields.Selection([('M', 'Masculin'), ('F', 'Féminin')], string='Genre', related="assure_id.genre",
                             store=True, readonly=True)
    adresse = fields.Char(string='Adresse', related="assure_id.adresse", store=True, readonly=True)
    id_fiche = fields.Char(string='ID Fiche', related="assure_id.id_fiche", store=True, readonly=True)
    num_dossier = fields.Char(string='Numéro Dossier', related="assure_id.num_dossier", store=True, readonly=True)
    date_dossier = fields.Date(string='Date Dossier', related="assure_id.date_dossier", store=True, readonly=True)
    date_cessation_activites = fields.Date(string='Date Cessation Activités',
                                           related="assure_id.date_cessation_activites",
                                           store=True, readonly=True)
    date_effet = fields.Date(string='Date Effet', related="assure_id.date_effet", store=True, readonly=True)
    date_revision = fields.Date(string='Date Révision', related="assure_id.date_revision", store=True, readonly=True)
    montant_servies = fields.Float(string='Montant Servies', related="assure_id.montant_servies", store=True,
                                   readonly=True)
    regime_salarie = fields.Integer(string='Régime Salarié', related="assure_id.regime_salarie", store=True,
                                    readonly=True)
    non_salarie = fields.Integer(string='Non Salarié', related="assure_id.non_salarie", store=True, readonly=True)
    regime_etranger = fields.Integer(string='Régime Étranger', related="assure_id.regime_etranger", store=True,
                                     readonly=True)
    moudjahid = fields.Boolean(string='Moudjahid', related="assure_id.moudjahid", store=True, readonly=True)
    fils_chahid = fields.Boolean(string='Fils de Chahid', related="assure_id.fils_chahid", store=True, readonly=True)
    gratuit = fields.Boolean(string='Gratuit', related="assure_id.gratuit", store=True, readonly=True)
    autres_ressources = fields.Char(string='Autres Ressources', related="assure_id.autres_ressources", store=True,
                                    readonly=True)

    @api.constrains('reunion_ids', 'decision_ids')
    def _check_unique_decision_per_reunion(self):
        """ Vérifie qu'un recours dans une réunion n'a qu'une seule décision """
        for recours in self:
            # if recours.reunion_ids and len(recours.decision_ids) > 1:
            # if recours.decision_state_nationale and len(recours.decision_ids) > 2:
            #     #if len(recours.decision_ids) > 1:
            #     raise ValidationError("Un recours ne peut avoir qu'une seule décision par réunion.")
            if recours.decision_state and recours.state == 'en_cours' and len(recours.decision_ids) > 1:
                raise ValidationError("Un recours ne peut avoir qu'une seule décision par réunion1.")

            if recours.decision_state and recours.state == 'en_coursN' and len(recours.decision_ids) > 2:
                raise ValidationError("Un recours ne peut avoir qu'une seule décision par réunion2.")

    # consulter la fiche décision
    def action_voir_decision(self):
        print(self.reunion_id)
        recours_id = self.env.context.get('recours_id')
        # reunion_id = self.env.context.get('reunion_id')

        recours = self.env['recours.recours'].browse(recours_id)
        # reunion = self.env['recours.reunion'].browse(reunion_id)
        reunion = self.reunion_ids[0]
        # reunion_id = reunion.id
        print(self.reunion_id)
        decision = recours.decision_ids and recours.decision_ids[0]

        annee = datetime.now().year
        date_aujourdhui = datetime.today().date()

        data = {
            'annee': annee,
            'date_aujourdhui': date_aujourdhui,
            'reunion_id': reunion.id,
            'agence_nom': recours.assure_id.agence_id.name,
            'assure_nom': recours.assure_id.nom + " " + recours.assure_id.prenom,
            'assure_id': recours.assure_id.id,
            'recours_date': recours.date,
            'recours_objet': recours.objet,
            'reunion_date': reunion.date,
            'decision': decision.state,
            'decision_texte': decision.texte,
            'lois_affichage': decision.lois_affichage
        }

        print(recours.id)

        return self.env.ref('gestion_recours.action_report_decision').report_action(self, data=data, config=False)

    personnel_id = fields.Many2one('hr.employee', string='Directeur conteste décision')
    # decision_id = fields.Many2one("recours.decision", string='Décision')
    decision_state = fields.Char(compute='_get_first_decision_state', string='Décision')
    decision_state_nationale = fields.Char(compute='_get_second_decision_state', string='Décision')

    # Méthode pour obtenir l'état du premier élément de decision_ids
    def _get_first_decision_state(self):
        for record in self:
            if record.decision_ids and record.decision_ids[0]:
                record.decision_state = record.decision_ids[0].state
            else:
                record.decision_state = False  # Valeur par défaut si aucun élément n'est présent

    def _get_second_decision_state(self):
        for record in self:
            if record.decision_ids and len(record.decision_ids) > 1:
                record.decision_state_nationale = record.decision_ids[1].state
            else:
                record.decision_state_nationale = False  # Valeur par défaut si aucun élément n'est présent

    @api.model
    def _get_personnel_from_user(self):
        return self.env['hr.employee'].search([('user_id', '=', self.env.uid)], limit=1).id

    def contester(self):
        for rec in self:
            if rec.dateN == False:
                rec.state = 'initN'
                rec.objetN = rec.objet
                rec.dateN = date.today()
                rec.personnel_id = self._get_personnel_from_user()

                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Recours contesté',
                        'message': "Le recours a été contesté.",
                        'type': 'success',
                        'sticky': False,
                    }
                }
            else:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Recours contesté',
                        'message': "Le recours a été déjà contesté.",
                        'type': 'danger',
                        'sticky': False,
                    }
                }

    def annuler_contester(self):
        for rec in self:
            rec.state = 'traite'
            rec.personnel_id = False
            rec.dateN = False
            rec.objetN = False

        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    # consulter la fiche décision
    def action_voir_decisionN(self):
        print("voir decision nationale")

        recours_id = self.env.context.get('recours_id')

        recours = self.env['recours.recours'].browse(recours_id)
        reunion = self.reunion_ids[0]

        decision = recours.decision_state_nationale and recours.decision_ids[1]

        annee = datetime.now().year
        date_aujourdhui = datetime.today().date()

        data = {
            'annee': annee,
            'date_aujourdhui': date_aujourdhui,
            'reunion_id': reunion.id,
            'agence_nom': reunion.commission_id.agence_id.name,
            'assure_nom': recours.personnel_id.name,
            'assure_id': recours.assure_id.id,
            'recours_date': recours.dateN,
            'recours_objet': recours.objetN,
            'reunion_date': reunion.date,
            'decision': decision.state,
            'decision_texte': decision.texte,
            'lois_affichage': decision.lois_affichage
        }

        # print(recours.id)

        return self.env.ref('gestion_recours.action_report_decisionN').report_action(self, data=data, config=False)

    @api.model
    def envoyer_email_recours_plus_10j(self):
        user = self.env.user
        date_limite = datetime.today() - timedelta(days=10)

        # Rechercher les recours anciens non traités pour l'agence du user
        recours_list = self.search([
            ('date', '=', date_limite.date()),
            ('assure_id.agence_id', '=', user.company_id.id),
            ('state', '!=', 'traite')  # adapte si besoin
        ])

        email_address = "cnrrecours@gmail.com"
        email_password = "kjtc myyh jvwq rcjf"  # ⚠️ À stocker dans le système de paramètres, pas en dur

        if recours_list:
            try:
                msg = EmailMessage()
                msg['Subject'] = "Alerte : Recours non traités depuis plus de 10 jours"
                msg['From'] = email_address
                msg['To'] = user.work_email

                msg.set_content(
                    f"Bonjour {user.name},\n\n"
                    f"Il y a actuellement {len(recours_list)} recours non traités déposés il y a plus de 10 jours "
                    f"dans votre agence ({user.company_id.name}).\n"
                    "Merci de prendre les mesures nécessaires.\n\n"
                    "Cordialement,\n"
                    "Système Recours CNR"
                )

                with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
                    smtp.login(email_address, email_password)
                    smtp.send_message(msg)

                _logger.info(f"Email envoyé avec succès à {msg['To']} !")

            except smtplib.SMTPRecipientsRefused:
                _logger.warning(f"Adresse e-mail invalide pour : {msg['To']}")
            except Exception as e:
                _logger.error(f"Erreur lors de l’envoi de l’e-mail à {msg['To']} : {e}")

        else:
            _logger.info("Aucun recours concerné à signaler.")

        return True

    est_en_retard = fields.Boolean(string="Retard de traitement", compute='_compute_retard', store=True)
    est_en_retard_national = fields.Boolean(string="Retard de traitement", compute='_compute_retard_national', store=True)

    @api.depends('date', 'state')
    def _compute_retard(self):
        for rec in self:
            if rec.date and rec.state not in ['traite']:
                delta = datetime.today().date() - rec.date
                rec.est_en_retard = delta.days > 10
            else:
                rec.est_en_retard = False

    @api.depends('dateN', 'state')
    def _compute_retard_national(self):
        for rec in self:
            if rec.dateN and rec.state not in ['traiteN']:
                delta = datetime.today().date() - rec.dateN
                rec.est_en_retard_national = delta.days > 10
            else:
                rec.est_en_retard_national = False
