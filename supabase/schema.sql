-- Aditivos de Contrato: estrutura do banco (Supabase)
-- Cole tudo no SQL Editor do Supabase e clique em Run.
-- Antes, troque os e-mails do final pelos da equipe que pode ver e editar.

create table if not exists public.autorizados (email text primary key);

create table if not exists public.aditivos (
  id text primary key,
  data jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

create table if not exists public.config (
  id text primary key,
  data jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

-- Quem está logado só passa se o e-mail estiver na lista de autorizados
create or replace function public.e_autorizado() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (
    select 1 from public.autorizados
    where lower(email) = lower(coalesce(auth.jwt() ->> 'email', ''))
  );
$$;

alter table public.autorizados enable row level security;
alter table public.aditivos    enable row level security;
alter table public.config      enable row level security;

drop policy if exists "equipe le e edita aditivos" on public.aditivos;
create policy "equipe le e edita aditivos" on public.aditivos
  for all to authenticated using (public.e_autorizado()) with check (public.e_autorizado());

drop policy if exists "equipe le e edita config" on public.config;
create policy "equipe le e edita config" on public.config
  for all to authenticated using (public.e_autorizado()) with check (public.e_autorizado());

drop policy if exists "cada um ve o proprio acesso" on public.autorizados;
create policy "cada um ve o proprio acesso" on public.autorizados
  for select to authenticated using (lower(email) = lower(coalesce(auth.jwt() ->> 'email', '')));

-- Permissões das tabelas (projetos novos do Supabase não liberam sozinhos)
grant usage on schema public to authenticated, service_role;
grant select, insert, update, delete on public.aditivos, public.config to authenticated, service_role;
grant select on public.autorizados to authenticated;
grant select, insert, update, delete on public.autorizados to service_role;
grant execute on function public.e_autorizado() to authenticated, service_role;

-- Atualização ao vivo entre quem está com o site aberto
alter publication supabase_realtime add table public.aditivos, public.config;

-- E-mails autorizados (troque pelos reais; dá para incluir mais depois com novos inserts)
insert into public.autorizados (email) values
  ('seu.email@empresa.com.br'),
  ('outra.pessoa@empresa.com.br')
on conflict do nothing;
