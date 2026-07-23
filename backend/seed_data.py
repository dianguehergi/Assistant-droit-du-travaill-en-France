"""Contenu juridique officiel de départ (droit du travail français).
Sources : Code du travail (legifrance.gouv.fr) et service-public.fr.
Ces extraits vulgarisés permettent à l'assistant RAG de répondre dès le démarrage."""

SEED_DOCUMENTS = [
    {
        "title": "Congés payés",
        "source_type": "web",
        "source_ref": "https://www.service-public.fr/particuliers/vosdroits/F2258",
        "official_ref": "Code du travail, art. L3141-1 à L3141-33",
        "text": (
            "Tout salarié a droit à des congés payés, quel que soit son emploi, sa catégorie ou sa "
            "qualification, la nature de sa rémunération et son horaire de travail. Le salarié acquiert "
            "2,5 jours ouvrables de congé par mois de travail effectif chez le même employeur, soit 30 jours "
            "ouvrables (5 semaines) pour une année complète de travail. La période de référence pour "
            "l'acquisition des congés s'étend en général du 1er juin de l'année précédente au 31 mai de "
            "l'année en cours. L'employeur ne peut pas remplacer la prise effective des congés par une "
            "indemnité, sauf en cas de rupture du contrat de travail. La durée des congés pouvant être pris "
            "en une seule fois ne peut excéder 24 jours ouvrables (congé principal). Le fractionnement du "
            "congé principal peut ouvrir droit à des jours supplémentaires. L'indemnité de congés payés est "
            "au moins égale au dixième de la rémunération brute totale perçue par le salarié au cours de la "
            "période de référence, ou au maintien du salaire (règle du maintien de salaire), la formule la "
            "plus favorable étant retenue."
        ),
    },
    {
        "title": "Période d'essai",
        "source_type": "web",
        "source_ref": "https://www.service-public.fr/particuliers/vosdroits/F1643",
        "official_ref": "Code du travail, art. L1221-19 à L1221-26",
        "text": (
            "La période d'essai permet à l'employeur d'évaluer les compétences du salarié dans son travail et "
            "au salarié d'apprécier si les fonctions occupées lui conviennent. Pour un contrat à durée "
            "indéterminée (CDI), la durée maximale de la période d'essai est de 2 mois pour les ouvriers et "
            "employés, 3 mois pour les agents de maîtrise et techniciens, et 4 mois pour les cadres. Elle "
            "peut être renouvelée une fois si un accord de branche étendu le prévoit et si la lettre "
            "d'engagement ou le contrat le mentionne. En cas de rupture pendant la période d'essai, un délai "
            "de prévenance doit être respecté : il varie de 24 heures à 1 mois selon la durée de présence du "
            "salarié. Pour un CDD, la période d'essai ne peut dépasser 1 jour par semaine dans la limite de "
            "2 semaines pour les contrats d'au maximum 6 mois, et 1 mois pour les contrats plus longs."
        ),
    },
    {
        "title": "Préavis de démission et de licenciement",
        "source_type": "web",
        "source_ref": "https://www.service-public.fr/particuliers/vosdroits/F1652",
        "official_ref": "Code du travail, art. L1234-1 et L1237-1",
        "text": (
            "Le préavis est la période qui s'écoule entre l'annonce de la rupture du contrat (licenciement ou "
            "démission) et la fin effective du contrat. En cas de licenciement pour un motif autre qu'une "
            "faute grave ou lourde, la durée légale minimale du préavis est de : aucun préavis légal si "
            "l'ancienneté est inférieure à 6 mois (sauf convention ou usage), 1 mois pour une ancienneté "
            "entre 6 mois et 2 ans, et 2 mois pour une ancienneté d'au moins 2 ans. En cas de démission, la "
            "durée du préavis est fixée par la convention collective, le contrat ou les usages. Pendant le "
            "préavis, le contrat de travail continue de produire ses effets : le salarié travaille et perçoit "
            "sa rémunération habituelle. La faute grave et la faute lourde privent le salarié de préavis."
        ),
    },
    {
        "title": "Durée légale du travail et heures supplémentaires",
        "source_type": "web",
        "source_ref": "https://www.service-public.fr/particuliers/vosdroits/F1911",
        "official_ref": "Code du travail, art. L3121-27 à L3121-39",
        "text": (
            "La durée légale du travail effectif des salariés à temps complet est fixée à 35 heures par "
            "semaine. Cette durée constitue le seuil de déclenchement des heures supplémentaires. Toute heure "
            "accomplie au-delà de 35 heures hebdomadaires est une heure supplémentaire, majorée. Sauf accord "
            "collectif prévoyant un taux différent (au moins 10 %), la majoration est de 25 % pour les 8 "
            "premières heures supplémentaires (de la 36e à la 43e heure) et de 50 % pour les heures suivantes. "
            "La durée quotidienne maximale de travail est en principe de 10 heures. La durée hebdomadaire "
            "maximale est de 48 heures sur une même semaine et de 44 heures en moyenne sur 12 semaines "
            "consécutives. Le contingent annuel d'heures supplémentaires est fixé par accord collectif, à "
            "défaut à 220 heures par an et par salarié."
        ),
    },
    {
        "title": "SMIC (salaire minimum)",
        "source_type": "web",
        "source_ref": "https://www.service-public.fr/particuliers/vosdroits/F2300",
        "official_ref": "Code du travail, art. L3231-1 à L3231-12",
        "text": (
            "Le Smic (salaire minimum interprofessionnel de croissance) est le salaire horaire minimum légal "
            "que l'employeur doit verser au salarié. Aucun salarié majeur ne peut être payé en dessous du "
            "Smic. Le montant du Smic est revalorisé au moins une fois par an, au 1er janvier, en fonction de "
            "l'inflation et de l'évolution du salaire horaire de base ouvrier et employé. Une revalorisation "
            "en cours d'année est automatique lorsque l'indice des prix à la consommation augmente d'au moins "
            "2 %. Des minorations peuvent s'appliquer aux jeunes de moins de 18 ans ayant moins de 6 mois de "
            "pratique professionnelle (abattement de 10 % avant 18 ans, 20 % avant 17 ans) et aux apprentis."
        ),
    },
    {
        "title": "Rupture conventionnelle",
        "source_type": "web",
        "source_ref": "https://www.service-public.fr/particuliers/vosdroits/F1338",
        "official_ref": "Code du travail, art. L1237-11 à L1237-16",
        "text": (
            "La rupture conventionnelle est un mode de rupture du CDI d'un commun accord entre l'employeur et "
            "le salarié. Elle ne peut être imposée par l'une ou l'autre des parties. La procédure comprend un "
            "ou plusieurs entretiens, la signature d'une convention de rupture, puis un délai de rétractation "
            "de 15 jours calendaires pour chacune des parties. La convention doit ensuite être homologuée par "
            "la Dreets (ex-Direccte), qui dispose d'un délai d'instruction de 15 jours ouvrables. Le salarié "
            "a droit à une indemnité spécifique de rupture conventionnelle, dont le montant ne peut être "
            "inférieur à celui de l'indemnité légale de licenciement. La rupture conventionnelle ouvre droit "
            "aux allocations chômage (ARE) sous réserve de remplir les conditions."
        ),
    },
    {
        "title": "Licenciement pour motif personnel",
        "source_type": "web",
        "source_ref": "https://www.service-public.fr/particuliers/vosdroits/F1139",
        "official_ref": "Code du travail, art. L1232-1 à L1232-6",
        "text": (
            "Tout licenciement pour motif personnel doit être justifié par une cause réelle et sérieuse. La "
            "procédure impose : la convocation du salarié à un entretien préalable par lettre recommandée ou "
            "remise en main propre, la tenue de l'entretien préalable (au moins 5 jours ouvrables après "
            "présentation de la convocation), puis la notification du licenciement par lettre recommandée "
            "avec accusé de réception, au plus tôt 2 jours ouvrables après l'entretien. La lettre de "
            "licenciement doit énoncer précisément les motifs. Le salarié licencié pour un motif autre qu'une "
            "faute grave ou lourde et comptant au moins 8 mois d'ancienneté a droit à une indemnité légale de "
            "licenciement. Le salarié peut contester son licenciement devant le conseil de prud'hommes."
        ),
    },
    {
        "title": "Contrat à durée déterminée (CDD)",
        "source_type": "web",
        "source_ref": "https://www.service-public.fr/particuliers/vosdroits/F41",
        "official_ref": "Code du travail, art. L1242-1 à L1245-1",
        "text": (
            "Le contrat à durée déterminée (CDD) ne peut être conclu que pour l'exécution d'une tâche précise "
            "et temporaire et seulement dans les cas prévus par la loi (remplacement d'un salarié absent, "
            "accroissement temporaire d'activité, emploi saisonnier, etc.). Il ne peut avoir pour objet de "
            "pourvoir durablement un emploi lié à l'activité normale et permanente de l'entreprise. Le CDD "
            "doit être établi par écrit et comporter la définition précise de son motif. La durée totale, "
            "renouvellements compris, ne peut dépasser 18 mois en règle générale (avec des exceptions à 9 ou "
            "24 mois). À l'échéance du terme, le salarié perçoit une indemnité de fin de contrat (prime de "
            "précarité) égale à 10 % de la rémunération totale brute, sauf exceptions. Le non-respect des "
            "règles peut entraîner la requalification du CDD en CDI."
        ),
    },
]
