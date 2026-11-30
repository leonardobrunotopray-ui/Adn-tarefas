# Site externo dos Aditivos (em espera)

O painel principal é o artefato do Claude (`aditivos.html`). O site externo
(GitHub Pages + Supabase) está **em espera**: `docs/index.html` publica só um
aviso "Página em pausa", sem login e sem acesso ao banco.

## O que já está pronto para reativar
- `tools/build_site.py`: gera o site a partir de `aditivos.html`, trocando o
  armazenamento do Claude por um adaptador do Supabase, com login por e-mail e
  senha (só convidados) e a tela "Equipe" para administradores.
- `supabase/schema.sql`: tabelas `aditivos`, `config`, `autorizados`, regras de
  acesso (RLS) e permissões.
- `supabase/functions/equipe/index.ts`: função para convidar, listar, gerar
  nova senha, tornar admin e remover acessos.
- `supabase/site-config.json`: URL e chave pública do projeto.

## Para reativar
1. Em `supabase/site-config.json`, mude `"standby": true` para `false`.
2. Rode `python3 tools/build_site.py` e faça commit/push de `docs/`.
3. Migre os dados atuais do artefato para o Supabase (tabelas `aditivos` e `config`).
4. Confira se o GitHub Pages está ligado (branch desta pasta `/docs`).

Nunca commitar dados, senhas ou a chave secreta: o repositório é público.
