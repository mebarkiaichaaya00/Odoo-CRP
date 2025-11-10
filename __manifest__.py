{
    'name': 'Gestion des Recours',
    'version': '1.0',
    'summary': 'Module de gestion des recours pour la CNR',
    'description': """
        Ce module permet la gestion complète des recours, incluant :
        - Le dépôt de recours par les assurés
        - Le suivi des recours
        - ...
    """,
    'author': 'MEBARKI Aicha Aya',
    'category': 'CNR',
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
    "depends": ["web", "base", "mail", "hr"],
    'data': [
        'security/groups.xml',  # Ajout des groupes
        'security/ir.model.access.csv',  # Fichier pour les règles d'accès (voir étape 4)
        'views/assure.xml',
        'views/agence.xml',
        'views/personnel.xml',
        'views/commission.xml',
        'views/membre.xml',
        'views/loi.xml',
        'views/recours.xml',
        'views/recours_directeur.xml',
        'views/recours_nationals.xml',
        'views/reunion.xml',
        'views/reunion_directeur.xml',
        'views/reunion_nationale.xml',
        'views/reunions_terminées.xml',
        'views/reunions_terminées_nationales.xml',
        'views/reunion_en_cours.xml',
        'views/reunion_en_cours_national.xml',
        'views/decision.xml',
        'views/decision_directeur.xml',
        'views/fiche_decision.xml',
        'views/fiche_decision_nationale.xml',
        'views/PV.xml',
        'views/report.xml',
        'views/menu.xml'
    ]
}
