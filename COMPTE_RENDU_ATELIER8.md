Module : Développement et déploiement d’applications intelligentes

Enseignante : Pr. Soukaina Gouraguine

Année universitaire 2026 – 2027

**COMPTE RENDU DE L’ATELIER 8**

Intégrer un LLM local dans une application intelligente

*Projet HousePrice_AI : de la demande en langage naturel à la prédiction immobilière*


**Sommaire**

> 1\. Introduction et contexte
>
> 2\. Installation et vérification de l’environnement
>
> 3\. Étape 1 : découvrir Ollama et appeler le LLM
>
> 4\. Étape 2 : extraire les caractéristiques d’un logement
>
> 5\. Étape 3 : valider les données avec Pydantic
>
> 6\. Étape 4 : connecter le LLM au modèle HousePrice_AI
>
> 7\. Étape 5 : expérimentations et analyse des limites
>
> 8\. Étape 6 : tests et synthèse
>
> 9\. Questions de synthèse
>
> 10\. Conclusion

# 1. Introduction et contexte

Dans l’atelier 7, l’équipe data de l’agence immobilière a entraîné un modèle qui estime le prix d’un logement en dirhams à partir de six caractéristiques, avec un suivi des expériences par MLflow et un versionnement des données par DVC. Jusqu’ici, l’utilisateur devait remplir ces champs lui-même.

L’objectif de l’atelier 8 est de permettre à l’utilisateur de décrire le logement en une phrase. Un LLM exécuté localement avec Ollama extrait les caractéristiques au format JSON, Pydantic contrôle ces données, puis le pipeline scikit-learn de l’atelier 7 (models/model.joblib) estime le prix.

| **N°** | **Composant**                  | **Rôle**                                           |
|--------|--------------------------------|----------------------------------------------------|
| 1      | Message utilisateur            | Description libre du logement                      |
| 2      | LLM local (Ollama, qwen2.5:7b) | Comprend la phrase et extrait les caractéristiques |
| 3      | JSON                           | Structure les informations en champs et valeurs    |
| 4      | Pydantic (HouseFeatures)       | Vérifie les champs, les types et les contraintes   |
| 5      | Modèle ML HousePrice_AI        | Estime le prix à partir des données validées       |
| 6      | Résultat                       | Prix estimé en MAD                                 |

Point essentiel : le LLM ne calcule jamais le prix. Il interprète la phrase ; la prédiction est faite par le modèle de régression entraîné à l’atelier 7.

## 1.1 Fichiers ajoutés au dépôt HousePrice_AI

> app/\_\_init\_\_.py fait de app un package (exécution avec python -m app.xxx)
>
> app/llm_test.py premier appel HTTP à Ollama (étape 1)
>
> app/nlp.py prompt, appel Ollama en JSON, validation (étapes 2 et 3)
>
> app/schemas.py schéma Pydantic HouseFeatures (étape 3)
>
> app/test_validation.py test d’une donnée acceptée et d’une donnée rejetée (étape 3)
>
> app/main.py application complète : phrase -\> JSON -\> Pydantic -\> prix (étape 4)
>
> app/run_experiments.py exécute toutes les expériences de l’étape 5 et enregistre les résultats
>
> requirements.txt ajout de requests et pydantic

# 2. Installation et vérification de l’environnement

Le guide d’installation proposait qwen2.5:1.5b. Nous avons utilisé qwen2.5:7b, plus grand et généralement plus fiable pour l’extraction, au prix d’un téléchargement plus lourd (environ 4,7 Go) et de réponses plus lentes sans GPU. En conséquence, MODEL_NAME a été changé dans app/nlp.py et app/llm_test.py, et le délai d’attente des requêtes est passé de 120 à 300 secondes, car le premier appel charge le modèle en mémoire.

> PS\> ollama --version
>
> ollama version is 0.40.22
>
> PS\> ollama pull qwen2.5:7b
>
> PS\> ollama list
>
> PS\> python -m venv .venv ; .\\venv\Scripts\Activate.ps1
>
> PS\> pip install requests pydantic pandas joblib
>
> PS\> python -c "import requests, pydantic, pandas, joblib; print('Dépendances OK')"
>
> Dépendances OK
>
> PS\> dir models
>
> 15/12/2026 22:41 5.225.780 model.joblib

<img src="docs/atelier8/fig_ollama_list.png" title="ollama --version et ollama list : le modèle qwen2.5:7b (4,7 Go) est installé" style="width:6.25in;height:1.71875in" alt="ollama --version et ollama list : le modèle qwen2.5:7b (4,7 Go) est installé" />

*Figure 1 : ollama --version et ollama list : le modèle qwen2.5:7b (4,7 Go) est installé*

La liste montre aussi d’autres modèles déjà présents sur le poste (phi, mistral, qwen3.5:cloud) ; seul qwen2.5:7b est utilisé dans cet atelier. La version d’Ollama est 0.40.22.

<img src="docs/atelier8/fig_dir_models.png" title="preuve que models/model.joblib existe (dir models)" style="width:5.83333in;height:1.91667in" alt="preuve que models/model.joblib existe (dir models)" />

*Figure 2 : preuve que models/model.joblib existe (dir models)*

Le fichier models/model.joblib est le pipeline complet (prétraitement + RandomForestRegressor, 150 arbres, profondeur 8) produit par le dernier dvc repro de l’atelier 7. Il attend exactement les six colonnes area_m2, bedrooms, bathrooms, age_years, distance_center_km et neighborhood, conformément à src/train.py.

# 3. Étape 1 : découvrir Ollama et appeler le LLM

Le fichier app/llm_test.py envoie une requête POST à l’API locale /api/chat. Le payload contient le nom du modèle, la liste des messages et stream = False pour recevoir la réponse en une seule fois ; raise_for_status() lève une erreur si le code HTTP n’est pas un succès, et response.json() transforme la réponse en dictionnaire Python.

> PS\> python -m app.llm_test
>
> Un logement immobilier est une propriété fixe, telle qu'une maison, un appartement ou une parcelle
>
> de terre destinée à l'habitation, dont le titre de propriété est transferable mais qui est
>
> généralement considérée comme un bien à long terme.
>
> (temps de réponse : 42,08 s, chargement du modèle compris)

La réponse est une phrase cohérente en français, obtenue en 42,08 secondes. Ce temps élevé correspond au premier appel : Ollama charge d’abord les 4,7 Go du modèle 7B en mémoire. Les appels suivants ont pris entre 16 et 25 secondes. On remarque aussi que la définition est approximative (une « parcelle de terre » n’est pas un logement) : un LLM produit un texte plausible, pas forcément exact.

Problèmes rencontrés : (1) une première exécution a renvoyé « 404 Client Error: Not Found for url: http://localhost:11434/api/chat ». Le serveur Ollama répondait, mais le modèle demandé n’était pas installé sous ce nom ; Ollama renvoie 404 quand le modèle n’existe pas localement. Solution : utiliser dans le code exactement le nom affiché par ollama list (qwen2.5:7b). (2) Lors de la série de tests, le tout premier appel de app.llm_test a renvoyé « 500 Server Error: Internal Server Error », alors que le même appel, relancé quelques secondes plus tard, a réussi. Une erreur 500 vient du serveur Ollama lui-même ; elle est probablement liée au chargement du modèle en mémoire à ce moment-là, mais la cause exacte n’a pas été établie. Une application réelle devrait donc prévoir une nouvelle tentative en cas d’erreur 500.

## Questions

**Question 1. Quel est le rôle d’Ollama ?**

Ollama télécharge, stocke et exécute le modèle de langage sur notre propre poste, et l’expose par une API HTTP locale. Il sert d’intermédiaire entre notre application Python et le LLM : l’application n’a pas besoin de charger le modèle elle-même ni d’utiliser une clé API externe.

**Question 2. À quoi sert l’adresse http://localhost:11434 ?**

C’est l’adresse du serveur Ollama sur la machine locale (localhost) et son port d’écoute par défaut (11434). L’application y envoie ses requêtes, par exemple POST /api/chat. Le trafic ne quitte pas l’ordinateur.

**Question 3. Quelle différence entre le message envoyé et la réponse reçue ?**

Le message envoyé est la consigne (rôle user) placée dans le payload avec le nom du modèle et les options. La réponse reçue est un objet JSON produit par Ollama qui contient notamment le message généré (rôle assistant, champ message.content), le nom du modèle et des informations techniques (durées, nombre de jetons). Le contenu est généré par le modèle : il n’est ni garanti exact ni toujours identique.

# 4. Étape 2 : extraire les caractéristiques d’un logement

La fonction extract_raw_features(message) de app/nlp.py construit un prompt qui fixe le rôle (assistant immobilier), la tâche (extraire uniquement les informations présentes), les six champs attendus avec leurs noms exacts, la règle « n’invente aucune valeur, sinon null » et le format (JSON). Le payload ajoute deux réglages importants : format = "json", qui oblige Ollama à produire un JSON syntaxiquement valide, et temperature = 0, qui rend la réponse la plus stable possible.

> PS\> python -m app.nlp
>
> Message : Maison à Maarif de 120 m2, 3 chambres, 2 salles de bain, 10 ans, à 5.5 km du centre.
>
> {"area_m2": 120, "bedrooms": 3, "bathrooms": 2, "age_years": 10,
>
> "distance_center_km": 5.5, "neighborhood": "Maarif"}
>
> (temps : 24,10 s)

Deuxième exemple, avec la phrase complète du sujet (« Je cherche une maison à Maarif de 120 m², avec 3 chambres et 2 salles de bain. Elle a 10 ans et se trouve à 5,5 km du centre-ville. ») :

> {"area_m2": 120, "bedrooms": 3, "bathrooms": 2, "age_years": 10,
>
> "distance_center_km": 5.5, "neighborhood": "Maarif"}
>
> (temps : 21,95 s)

Dans les deux cas, les six champs sont extraits correctement, avec les noms exacts demandés, des nombres (et non du texte) et la virgule décimale « 5,5 » convertie en 5.5. Le JSON est identique pour les deux formulations.

## Questions

**Question 4. Pourquoi demander un JSON plutôt qu’une phrase ?**

Un programme ne peut pas exploiter de façon fiable une phrase libre : il faudrait l’analyser à nouveau. Un JSON a des clés fixes et des valeurs typées ; Python le convertit directement en dictionnaire, Pydantic peut le valider champ par champ et on peut le transformer en ligne de DataFrame pour le modèle ML.

**Question 5. Pourquoi demander au modèle de ne pas inventer les informations absentes ?**

Un LLM a tendance à compléter avec des valeurs plausibles. Une valeur inventée (par exemple un âge de 10 ans jamais mentionné) serait acceptée par Pydantic, car elle respecte le format, et produirait une estimation de prix fausse présentée comme fiable. Avec null, l’absence reste visible et l’application peut la traiter.

**Question 6. Que doit faire l’application si la surface ou le quartier manque ?**

Elle ne doit pas lancer la prédiction ni remplacer la valeur par une valeur par défaut. Elle signale les champs manquants et demande à l’utilisateur de compléter sa description. C’est ce que fait app/main.py avec la liste REQUIRED_FIELDS. La surface est la variable la plus influente sur le prix, et le quartier modifie l’estimation : une prédiction sans eux n’aurait pas de sens.

# 5. Étape 3 : valider les données avec Pydantic

Le schéma HouseFeatures (app/schemas.py) définit les six champs, tous optionnels (type \| None) pour pouvoir représenter une information absente, avec des contraintes : surface strictement positive (gt = 0), chambres et salles de bain entre 0 et 20, âge entre 0 et 200 ans, distance positive ou nulle. extra = "forbid" rejette tout champ non prévu. La fonction extract_features(message) de nlp.py appelle le LLM puis HouseFeatures.model_validate_json(raw).

> PS\> python -m app.test_validation
>
> area_m2=120.0 bedrooms=3 bathrooms=2 age_years=10.0 distance_center_km=5.5 neighborhood='Maarif'
>
> Données rejetées :
>
> 1 validation error for HouseFeatures
>
> area_m2
>
> Input should be greater than 0 \[type=greater_than, input_value=-50, input_type=int\]

<img src="docs/atelier8/fig_validation.png" title="validation réussie puis validation rejetée (area_m2 = -50)" style="width:6.25in;height:1.08333in" alt="validation réussie puis validation rejetée (area_m2 = -50)" />

*Figure 3 : validation réussie puis validation rejetée (area_m2 = -50)*

La donnée correcte est acceptée et convertie (120 devient 120.0 pour un champ float). La donnée avec une surface de -50 est rejetée, avec le champ fautif, la règle violée et la valeur reçue. Des tests complémentaires sur le même schéma ont donné :

| **Donnée testée**                                                  | **Résultat Pydantic**                                                    |
|--------------------------------------------------------------------|--------------------------------------------------------------------------|
| bedrooms = -2                                                      | Rejetée : Input should be greater than or equal to 0                     |
| distance_center_km = -3                                            | Rejetée : Input should be greater than or equal to 0                     |
| champ supplémentaire « price »                                     | Rejetée : Extra inputs are not permitted                                 |
| area_m2 = "cent vingt"                                             | Rejetée : Input should be a valid number                                 |
| 90 m², 2 chambres, neighborhood = "Casablanca", autres champs null | Acceptée (les null sont autorisés, « Casablanca » est une chaîne valide) |

## Questions

**Question 7. Une réponse JSON syntaxiquement correcte est-elle forcément correcte ?**

Non. La syntaxe garantit seulement que le texte est un JSON lisible. Le contenu peut être faux : un champ manquant ou mal nommé, un type inattendu (« cent vingt » au lieu de 120), une valeur impossible (-50 m²), une valeur mal extraite ou inventée par le LLM.

**Question 8. Que vérifie Pydantic ? Que ne peut-il pas vérifier ?**

Pydantic vérifie la présence et le nom des champs (et refuse les champs en trop grâce à extra = "forbid"), les types (avec conversion quand elle est possible) et les contraintes déclarées (bornes gt, ge, le). Il ne peut pas vérifier que la valeur correspond à ce que l’utilisateur a réellement dit, ni qu’elle est vraie : une surface de 210 m² au lieu de 120 m² sera acceptée. Il ne vérifie pas non plus que le quartier fait partie de ceux connus par le modèle, car le schéma n’impose aucune liste.

**Question 9. Pourquoi traiter les informations manquantes avant la prédiction ?**

Le pipeline de l’atelier 7 contient un SimpleImputer : si on lui transmet une valeur manquante, il la remplace silencieusement par la médiane (ou la modalité la plus fréquente) des données d’entraînement et renvoie quand même un prix. L’utilisateur recevrait une estimation qui ne correspond pas à son logement, sans le savoir. Il faut donc détecter les champs manquants avant et demander à l’utilisateur de compléter.

# 6. Étape 4 : connecter le LLM au modèle HousePrice_AI

app/main.py charge le pipeline models/model.joblib, demande une description, appelle extract_features, affiche les valeurs validées, vérifie la liste REQUIRED_FIELDS et, seulement si tout est présent, construit un DataFrame d’une ligne avec les mêmes colonnes que l’entraînement et appelle model.predict.

Correction apportée au code du sujet : les instructions print("\\nCaractéristiques ...") contenaient une double barre oblique, ce qui affiche littéralement « \n » au lieu d’un saut de ligne. Elles ont été remplacées par "\n". De plus, nlp.py transforme l’erreur de connexion brute de requests en message compréhensible (voir étape 6).

> PS\> python -m app.main
>
> Décrivez le logement : Maison à Maarif de 120 m², 3 chambres, 2 salles de bain, 10 ans, à 5,5 km du centre.

<img src="docs/atelier8/fig_prediction.png" title="prédiction finale de HousePrice_AI : caractéristiques extraites et validées, puis prix estimé" style="width:6.25in;height:0.86458in" alt="prédiction finale de HousePrice_AI : caractéristiques extraites et validées, puis prix estimé" />

*Figure 4 : prédiction finale de HousePrice_AI : caractéristiques extraites et validées, puis prix estimé*

Résultat : le LLM a extrait les six caractéristiques, Pydantic les a validées, aucun champ ne manquait, et le modèle de l’atelier 7 a estimé le prix à 1 678 769,43 MAD.

Vérification : en donnant directement au modèle les valeurs exactes de la description (120 m², 3 chambres, 2 salles de bain, 10 ans, 5,5 km, Maarif), sans passer par le LLM, on obtient aussi 1 678 769,43 MAD. Les deux prix sont identiques, ce qui confirme que l’extraction est exacte et que le prix vient bien du modèle ML.

## Questions

**Question 10. Quel composant comprend la phrase ?**

Le LLM local (qwen2.5:7b exécuté par Ollama). Il interprète le langage naturel, y compris les nombres écrits en lettres, et le transforme en JSON.

**Question 11. Quel composant estime le prix ?**

Le pipeline de Machine Learning de l’atelier 7 (models/model.joblib : prétraitement + RandomForestRegressor), via model.predict. Le LLM ne fait aucun calcul de prix.

**Question 12. Pourquoi transmettre au modèle les mêmes variables que pendant l’entraînement ?**

Le pipeline a appris à partir de colonnes précises : il sélectionne les colonnes par leur nom, les standardise avec les moyennes apprises et encode le quartier avec les modalités vues. Une colonne manquante ou mal nommée provoque une erreur ; une variable supplémentaire n’a jamais été apprise et ne peut pas être utilisée ; une variable dans une autre unité donne un prix faux sans erreur. Pour le quartier, la valeur doit aussi être l’une des modalités d’entraînement (Maarif, Centre, Ain Sebaa, Sidi Maarouf) : nos tests montrent qu’une valeur inconnue comme « Casablanca » ou « maarif » en minuscules est ignorée sans message par l’encodeur (handle_unknown = "ignore"), et le modèle renvoie tout de même un prix (1 697 862,54 MAD) qui ne tient plus compte du quartier.

| **Quartier transmis au modèle (autres valeurs : 120 m², 3 ch., 2 sdb, 10 ans, 5,5 km)** | **Prix prédit (MAD)** |
|-----------------------------------------------------------------------------------------|-----------------------|
| Maarif                                                                                  | 1 678 769,43          |
| Centre                                                                                  | 1 708 237,77          |
| Ain Sebaa                                                                               | 1 682 168,06          |
| Sidi Maarouf                                                                            | 1 694 039,76          |
| Casablanca (inconnu)                                                                    | 1 697 862,54          |
| maarif (minuscules, inconnu)                                                            | 1 697 862,54          |

# 7. Étape 5 : expérimentations et analyse des limites

Toutes les expériences ont été lancées avec le script app/run_experiments.py, qui pour chaque message mesure le temps de réponse, enregistre le JSON brut, le résultat de la validation Pydantic, les champs manquants et, le cas échéant, le prix estimé. Les résultats sont enregistrés dans results/atelier8_resultats.json et results/atelier8_resultats.txt. L’ensemble (ollama list, test du LLM, test de validation, expériences et prédiction finale) a été lancé d’un seul coup par le script run_atelier8.bat, qui enregistre chaque sortie dans le dossier results. Les figures de ce compte rendu reproduisent ces sorties enregistrées. Tous les appels ont été faits avec qwen2.5:7b, sur processeur.

> PS\> python -m app.run_experiments

## Exercice 1 : même logement, formulations différentes

A : « Maison à Maarif, 120 m², 3 chambres, 2 salles de bain, 10 ans, à 5,5 km du centre. »

B : « Je souhaite acheter à Maarif une maison de 120 mètres carrés, comprenant trois chambres et deux salles de bain. Elle a dix ans et se situe à cinq kilomètres et demi du centre. »

| **Formulation** | **JSON extrait**                                                                                | **Temps (s)** | **Prix estimé (MAD)** |
|-----------------|-------------------------------------------------------------------------------------------------|---------------|-----------------------|
| A (chiffres)    | area_m2 120, bedrooms 3, bathrooms 2, age_years 10, distance_center_km 5.5, neighborhood Maarif | 19,81         | 1 678 769,43          |
| B (en lettres)  | area_m2 120, bedrooms 3, bathrooms 2, age_years 10, distance_center_km 5.5, neighborhood Maarif | 20,54         | 1 678 769,43          |

Oui, les deux formulations produisent exactement les mêmes valeurs, donc le même prix. La formulation B était pourtant plus difficile : il fallait convertir « trois », « deux », « dix » en nombres, « mètres carrés » en m² et surtout « cinq kilomètres et demi » en 5.5. Le modèle qwen2.5:7b y est parvenu sans erreur. La seule différence est le temps de réponse, légèrement plus long pour B (20,54 s contre 19,81 s), écart trop faible pour être significatif. Ce résultat est rassurant mais ne prouve pas que l’extraction sera toujours juste : un modèle plus petit (comme qwen2.5:1.5b proposé par le sujet) ou une formulation plus ambiguë pourraient donner des valeurs différentes, et toute erreur sur une variable modifierait le prix.

## Exercice 2 : informations manquantes

| **Message**                                                                       | **JSON extrait**                                                                                           | **Champs manquants signalés**                               | **Prédiction** |
|-----------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------|----------------|
| « Je cherche un appartement de 90 m² avec deux chambres à Casablanca. » (20,32 s) | area_m2 90, bedrooms 2, bathrooms null, age_years null, distance_center_km null, neighborhood "Casablanca" | bathrooms, age_years, distance_center_km                    | Non lancée     |
| « Je cherche une grande maison familiale dans un quartier calme. » (17,16 s)      | tous les champs numériques null, neighborhood "calme"                                                      | area_m2, bedrooms, bathrooms, age_years, distance_center_km | Non lancée     |

Le LLM a bien respecté la consigne pour les valeurs numériques : il n’a inventé ni surface, ni âge, ni distance, et a mis null. Pour la première phrase, il manque les salles de bain, l’âge et la distance ; pour la seconde, toutes les valeurs numériques manquent, car « grande » n’est pas une mesure.

En revanche, le champ neighborhood montre deux erreurs d’interprétation. « Casablanca » est une ville, pas un quartier connu du modèle. Plus grave, dans la seconde phrase, le LLM a rempli neighborhood avec « calme », qui est un adjectif et non un nom de quartier : c’est une valeur mal extraite, acceptée par Pydantic car c’est une chaîne de caractères. Ces deux valeurs ne sont pas signalées comme manquantes ; elles seraient ignorées sans message par le modèle (voir étape 4).

L’application ne doit lancer la prédiction dans aucun des deux cas. Le pipeline compléterait les valeurs absentes par des médianes et donnerait un prix sans rapport avec le logement décrit. Elle affiche donc « Informations manquantes : … » et demande de compléter la description.

## Exercice 3 : données incohérentes

| **Message testé**                        | **Valeur extraite par le LLM** | **Résultat Pydantic**                               | **Temps (s)** |
|------------------------------------------|--------------------------------|-----------------------------------------------------|---------------|
| Maison à Maarif de -50 m², 3 chambres, … | area_m2 = -50                  | Rejeté : Input should be greater than 0             | 19,30         |
| … 120 m², -2 chambres, …                 | bedrooms = -2                  | Rejeté : Input should be greater than or equal to 0 | 18,93         |
| … à -3 km du centre                      | distance_center_km = -3        | Rejeté : Input should be greater than or equal to 0 | 18,59         |

Le LLM a recopié fidèlement les valeurs négatives, sans les corriger : son rôle est d’extraire, pas de juger. Les données sont rejetées à l’étape de validation Pydantic, après l’extraction par le LLM et avant le modèle ML : area_m2 = -50 viole la contrainte gt = 0, bedrooms = -2 et distance_center_km = -3 violent ge = 0. Le modèle ML n’est donc jamais appelé avec ces valeurs impossibles. Cela montre l’intérêt de séparer les rôles : le LLM comprend, Pydantic contrôle.

## Exercice 4 : température

Le même message (formulation B) a été envoyé cinq fois avec temperature = 0, puis cinq fois avec temperature = 1.

| **Essai** | **Température** | **Extraction identique ?** | **Temps (s)** | **Observation**                                 |
|-----------|-----------------|----------------------------|---------------|-------------------------------------------------|
| 1         | 0               | Oui                        | 16,27         | Six champs corrects, prix 1 678 769,43 MAD      |
| 2         | 0               | Oui                        | 17,22         | JSON identique à l’essai 1                      |
| 3         | 0               | Oui                        | 21,66         | JSON identique à l’essai 1                      |
| 4         | 0               | Oui                        | 18,93         | JSON identique à l’essai 1                      |
| 5         | 0               | Oui                        | 19,80         | JSON identique à l’essai 1                      |
| 1         | 1               | Oui                        | 17,33         | JSON identique à ceux obtenus à température 0   |
| 2         | 1               | Oui                        | 24,96         | JSON identique ; temps le plus long de la série |
| 3         | 1               | Oui                        | 23,74         | JSON identique                                  |
| 4         | 1               | Oui                        | 20,70         | JSON identique                                  |
| 5         | 1               | Oui                        | 21,02         | JSON identique                                  |

Temps moyen : 18,78 s à température 0 et 21,55 s à température 1. Les dix extractions sont strictement identiques (mêmes valeurs, même prix).

Interprétation : la température règle le caractère aléatoire du choix des mots. À 0, le modèle choisit toujours le mot le plus probable, d’où des réponses identiques. À 1, il tire au sort parmi les mots possibles selon leur probabilité. Ici, même à 1, rien n’a changé : la consigne est très précise, le format JSON est imposé et les valeurs sont écrites dans le message, donc pour chaque mot une seule réponse est presque certaine et le tirage tombe toujours sur elle. La variabilité apparaîtrait plutôt sur un message ambigu ou une réponse en texte libre. L’écart de temps (environ 3 s en moyenne) reste faible et variable d’un essai à l’autre ; on ne peut pas en conclure que la température 1 est plus lente. Une température élevée n’apporte rien pour une extraction, qui doit être reproductible : on garde temperature = 0.

# 8. Étape 6 : tests et synthèse

| **Situation testée**   | **Résultat attendu**                         | **Résultat obtenu**                                                |
|------------------------|----------------------------------------------|--------------------------------------------------------------------|
| Description complète   | Caractéristiques extraites, prix affiché     | Conforme : six champs extraits, prix 1 678 769,43 MAD              |
| Description incomplète | Champs manquants signalés, pas de prédiction | Conforme : champs manquants listés, aucune prédiction (exercice 2) |
| Valeur impossible      | Rejet par Pydantic                           | Conforme : -50 m², -2 chambres et -3 km rejetés (exercice 3)       |
| Ollama arrêté          | Erreur de connexion compréhensible           | Conforme : message clair (figure ci-dessous)                       |

<img src="docs/atelier8/fig_ollama_stopped.png" title="comportement de l’application lorsque Ollama est arrêté" style="width:5.83333in;height:1.29167in" alt="comportement de l’application lorsque Ollama est arrêté" />

*Figure 5 : comportement de l’application lorsque Ollama est arrêté*

Avec le code d’origine, l’arrêt d’Ollama affichait l’exception brute de la bibliothèque requests (« HTTPConnectionPool(host='localhost', port=11434): Max retries exceeded … Connection refused »), peu compréhensible pour un utilisateur. nlp.py intercepte désormais requests.exceptions.ConnectionError et Timeout et renvoie un message qui indique la cause et la solution.

## Limites et précautions

- Le LLM peut mal interpréter un message : dans nos tests, il a placé l’adjectif « calme » dans le champ neighborhood. Il a en revanche bien converti les nombres en lettres et « cinq kilomètres et demi ».

- Pydantic valide la structure, les types et les bornes, mais pas la véracité : une valeur plausible mais fausse passe.

- Le quartier n’est pas contrôlé : une ville ou une faute de casse est acceptée par Pydantic puis ignorée par le modèle. Amélioration proposée : déclarer neighborhood avec le type Literal\["Maarif", "Centre", "Ain Sebaa", "Sidi Maarouf"\] et normaliser la casse avant la validation.

- La prédiction dépend de données synthétiques et du modèle de l’atelier 7 ; ce n’est pas une expertise immobilière.

- Le modèle 7B est lent sans GPU : 16 à 25 s par extraction et 42 s pour le premier appel, et une erreur 500 a été observée au tout premier appel. Les messages restent sur le poste, qui doit donc lui-même être protégé.

# 9. Questions de synthèse

**Question 13. Quelle est la différence entre un LLM et un modèle ML spécialisé dans la prédiction numérique ?**

Un LLM est un modèle généraliste, entraîné sur d’immenses volumes de texte, qui génère du texte mot par mot : il comprend et transforme le langage mais n’est pas conçu pour calculer une valeur précise et peut se tromper avec assurance. Le modèle HousePrice_AI est un modèle de régression entraîné sur nos données tabulaires pour une seule tâche : produire un prix à partir de six variables. Il est mesurable (MAE, RMSE, R²), déterministe et reproductible, mais ne comprend pas le langage.

**Question 14. Pourquoi utiliser un format JSON pour la réponse du LLM ?**

Parce que la sortie du LLM doit être exploitée par un programme : un JSON a des clés fixes et des valeurs typées, se convertit directement en dictionnaire Python, se valide avec Pydantic et se transforme en DataFrame pour le modèle. Avec format = "json", Ollama garantit en plus la validité syntaxique.

**Question 15. Pourquoi valider les données extraites avec Pydantic ?**

Parce que la sortie d’un LLM n’est pas fiable par nature. Pydantic sert de barrière entre le LLM et le modèle ML : il refuse les champs inconnus, les types incorrects et les valeurs impossibles (surface négative, 50 chambres), avec un message d’erreur précis. Le modèle ML ne reçoit ainsi que des données conformes à ce qu’il attend.

**Question 16. Une donnée acceptée par Pydantic est-elle forcément correcte ? Justifier.**

Non. Pydantic contrôle la forme, pas le fond. Si le LLM extrait 5 km au lieu de 5,5 km, ou invente un âge de 10 ans, la donnée respecte le schéma et elle est acceptée. Nos tests le montrent concrètement : pour « une grande maison familiale dans un quartier calme », le LLM a extrait neighborhood = « calme », un adjectif et non un quartier, et Pydantic l’a accepté ; de même, « Casablanca » est accepté alors que le modèle ne connaît pas ce quartier. Une donnée valide n’est donc pas nécessairement vraie.

**Question 17. Quel est le rôle d’Ollama dans l’architecture ?**

Ollama est le moteur d’exécution du LLM : il héberge le modèle qwen2.5:7b sur le poste et offre l’API HTTP locale (http://localhost:11434/api/chat) appelée par nlp.py. Il assure l’étape « compréhension de la phrase » de l’architecture, entre le message utilisateur et la validation Pydantic.

**Question 18. Pourquoi le modèle HousePrice_AI doit-il recevoir les mêmes variables que pendant son entraînement ?**

Parce que le pipeline sélectionne, standardise et encode les colonnes selon ce qu’il a appris : mêmes noms, mêmes unités (m², années, km) et mêmes modalités de quartier. Sinon on obtient une erreur, ou pire un prix faux sans aucune alerte, comme le montre le quartier inconnu ignoré par le OneHotEncoder.

**Question 19. Quels sont les risques si le LLM invente une caractéristique absente ?**

La valeur inventée est plausible, donc acceptée par Pydantic ; le contrôle des champs manquants ne se déclenche pas ; le modèle calcule un prix qui semble précis mais repose sur une information fausse. L’utilisateur et l’agence peuvent prendre une décision (prix de vente, offre d’achat) sur cette base, sans moyen de détecter l’erreur. C’est pourquoi le prompt impose null et pourquoi les valeurs extraites sont affichées à l’utilisateur avant le prix.

**Question 20. Quel est l’intérêt d’exécuter le LLM localement ? Quelles sont ses limites ?**

Intérêts : les descriptions ne sont pas envoyées à un fournisseur externe (confidentialité), pas de clé API ni de coût par requête, fonctionnement sans Internet après le téléchargement, maîtrise de la version du modèle. Limites : il faut une machine suffisamment puissante (mémoire, idéalement un GPU) ; les réponses sont lentes sur un processeur, surtout avec un modèle 7B ; les modèles locaux sont plus petits et moins précis que les grands modèles en ligne ; l’installation et les mises à jour sont à notre charge ; enfin les données restent sur le poste, qui doit être sécurisé.

# 10. Conclusion

Cet atelier a fait évoluer HousePrice_AI d’une application à champs structurés vers une application qui comprend une description en langage naturel. Le LLM local qwen2.5:7b, exécuté par Ollama, extrait les caractéristiques au format JSON ; Pydantic rejette les données non conformes (valeurs négatives, champs inconnus, types incorrects) ; l’application refuse de prédire quand une information manque ; et le pipeline de l’atelier 7 calcule toujours le prix. Chaque composant garde un rôle précis, ce qui rend le système contrôlable.

Les résultats sont bons sur les cas testés : avec qwen2.5:7b, les dix-neuf extractions ont été exactes sur les valeurs numériques, les deux formulations A et B donnent le même prix (1 678 769,43 MAD), les valeurs négatives sont toutes rejetées par Pydantic et les réponses sont identiques à température 0 comme à 1. Les tests ont aussi montré les limites : une donnée valide n’est pas forcément vraie (« calme » accepté comme quartier), un quartier inconnu passe la validation puis est ignoré sans alerte par le modèle, et chaque extraction prend environ 20 secondes sans GPU. Les prochaines améliorations seraient de restreindre neighborhood aux quartiers connus, d’afficher les valeurs extraites pour confirmation par l’utilisateur avant la prédiction et de tracer dans MLflow les extractions et les temps de réponse du LLM.

## Contenu du dépôt rendu

Dossier app (llm_test.py, nlp.py, schemas.py, main.py, test_validation.py, run_experiments.py), requirements.txt mis à jour, run_atelier8.bat, le dossier results (atelier8_resultats.json et .txt, ollama_list.txt, prediction.txt…), COMPTE_RENDU_ATELIER8.md et les figures dans docs/atelier8 (ollama list, prédiction finale, validation). Ni .venv ni les fichiers du modèle Ollama ne sont versionnés.
