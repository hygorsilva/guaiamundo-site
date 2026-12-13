# Atualizar as publicações do site

1. Para cada post novo do Instagram @guaiamundo.ia, salve a capa em `img/ig/<id>.jpg`
   (`<id>` é o código do link `instagram.com/p/<id>/`).
2. Acrescente o post no **início** de `data/posts.json` (a lista vai da mais nova para a mais antiga):
   - `id`: código do post
   - `date`: data da publicação, `AAAA-MM-DD`
   - `tag`: editoria escrita na capa (ex.: `AgorAI`, `Guia`, `Plantão`)
   - `title`: título da capa, terminando com ponto
   - `sub`: linha de apoio da capa
   - `cap`: legenda completa, sem hashtags
3. Rode `python3 tools/build.py` na raiz do repositório.
   Ele atualiza os 5 destaques do topo, as 6 publicações recentes da página inicial,
   a lista em `publicacoes.html` e recria todas as páginas `p-<id>.html`.

Regras de texto do site: não citar "Nordeste" nem o mangue/Manguebeat
(troque "no Nordeste" por "por aqui" ou tire a região; remova "Do mangue para o mundo.").
