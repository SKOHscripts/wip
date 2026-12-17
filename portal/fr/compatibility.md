# Compatibilité

Avec quel wip, et avec quelles versions de l’autre outil, va chaque version publiée de HERMES et de Kairos. HERMES et
Kairos gardent chacun leurs propres versions ; chaque version épingle une version de wip et déclare les versions de
l’autre outil avec lesquelles elle fonctionne ([décision 0005](../../docs/decisions/0005-coherent-versions.md), en
anglais).

Ce tableau est lu chaque jour dans les tags des versions des deux outils, jamais écrit à la main : la version de wip
est celle que désigne l’épingle `wip` de l’outil, et les versions compatibles sont celles que déclare son fichier
`suite.json` à ce tag. « Toute version » veut dire que les outils ne dépendent pas encore l’un de l’autre. Les
versions publiées avant que la suite ait des versions portent la mention « avant les versions ». Seules les versions
finales sont listées, pas les bêtas.

{{compatibility}}

Les données : [`portal/compatibility.json`](../compatibility.json).
