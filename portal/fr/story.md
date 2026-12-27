# Histoire

## Kairos : une liste qui se trie toute seule

Kairos est né d’un script Python dans un terminal Linux, qui classait les tâches de son auteur selon le score WSJF, et
rien d’autre. Une interface locale a suivi, et avec elle l’idée qui a fait l’outil : placer les tâches dans les trous de
l’agenda. Voyant que le besoin n’était pas que le sien, l’auteur a tout reconstruit en Kotlin Multiplatform pour tourner
sur Android, sur ordinateur et dans le navigateur, sans compte. Son apprentissage automatique reste sur l’appareil : ni
IA générative, ni cloud. Toute l’histoire est sur [le site de Kairos](https://skohscripts.github.io/Kairos/histoire/).

## HERMES : d’un outil en production à un logiciel libre

HERMES est d’abord une application web en Python qui pilote des produits informatiques en production : backlog
synchronisé entre outils de tickets, priorités partagées, dépendances, prévisions probabilistes. Il a été reconstruit au
grand jour, en Kotlin Multiplatform : son comportement a été inventorié, spécifié, puis réécrit domaine par domaine, sans
jamais être copié. La version 1.0.0 a pris le relais le 27 décembre 2026. Son
[site de documentation](https://skohscripts.github.io/hermes/) (en anglais) suit le travail.

## Pourquoi une suite

Les deux outils ont le même auteur et se rejoignent là où le travail d’une équipe devient la journée de chacun. Ils
avaient sans cesse besoin des mêmes choses : prévisions, jours fériés et jours ouvrés, un design, un outillage de
documentation. En décembre 2026, ils sont devenus une suite, [wip], avec un dépôt commun pour ce qu’ils partagent
([décision 0001](../../docs/decisions/0001-suite-and-common-repository.md), en anglais) : le code y vient quand un
second outil en a besoin, et chaque outil reste utilisable seul. Le même mois, le propriétaire a décidé que les
utilisateurs lisent les sites et que les pages GitHub y renvoient
([décision 0002](../../docs/decisions/0002-sites-first.md), en anglais) : ce portail en est le premier fruit.

Le nom se lit *work in progress*, « travail en cours » : les outils s’améliorent sans cesse, et les crochets sont un
clin d’œil au développement logiciel, où cette étiquette marque ce qui n’est pas encore fini.
