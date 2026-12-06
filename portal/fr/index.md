# [wip]

*Work in progress* (« travail en cours ») : une suite de deux outils qui travaillent ensemble, chacun utilisable seul.
Les outils s’améliorent sans cesse, et le nom est un clin d’œil au développement logiciel.

## Les deux outils

- **[HERMES](https://skohscripts.github.io/hermes/)** pilote les produits informatiques d’une équipe à partir de ses
  outils de tickets : il synchronise le backlog entre outils, partage la priorisation entre parties prenantes, résout
  les dépendances entre tickets et prévoit les dates de livraison de façon probabiliste. Il est en cours de réécriture
  en Kotlin Multiplatform, spécification d’abord : il n’y a encore rien à installer (site en anglais).
- **[Kairos](https://skohscripts.github.io/kairos/)** planifie ta journée : tu notes tes tâches, Kairos décide par quoi
  commencer et les place dans le temps libre de ton agenda. Son espace Équipe planifie la charge d’une équipe. Il
  tourne sur Android, sur ordinateur (Windows, Linux, macOS) et dans le navigateur, sans compte.

## Pourquoi ensemble

HERMES regarde les produits d’une équipe ; Kairos la journée de chacun et la charge d’une équipe. Ils se rejoignent là
où le travail d’une équipe devient la journée de quelqu’un, et partagent des besoins : prévisions et apprentissage
automatique, jours fériés et jours ouvrés, design et outillage de documentation. La suite leur donne un lieu commun
pour ce qu’ils partagent, sans rendre l’un dépendant de l’autre : chaque outil fonctionne seul, et aucun ne lit les
données de l’autre.

## Où en est la suite

La suite est planifiée en cinq étapes, des fondations communes au code partagé. La page
[avancement et feuille de route](progress.md) montre la part d’issues fermées par étape, phase de HERMES et version
de Kairos, et le travail ouvert en vagues. L’[histoire](story.md) raconte d’où vient chaque outil ; le
[plan](../../docs/plan/README.md) et les [décisions](../../docs/decisions/) (en anglais) disent comment la suite est
menée.
