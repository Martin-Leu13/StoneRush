-- =====================================================================================
-- StoneRush CUSTOM LEVELS - Datenbank bei Supabase einrichten
-- Komplett kopieren und im Supabase-Dashboard unter "SQL Editor" einfügen, dann "Run".
-- (Anleitung: ONLINE_ANLEITUNG.md)
--
-- Gespeichert wird nur, was das Spiel braucht: Spielernamen (aus dem Spiel, 1-10 Zeichen
-- A-Z, 0-9, Leerzeichen, Strich), Skin und Dash-Spur, Level, Likes und wer wem folgt.
-- Keine E-Mail-Adressen, keine echten Namen, keine Passwörter.
--
-- Jedes Gerät meldet sich anonym an (ohne E-Mail). Sicherheit über "Row Level Security":
-- jeder darf alles lesen, aber nur seine eigenen Spieler, Level, Likes und Folgen
-- anlegen, ändern und löschen.
-- =====================================================================================

-- Spieler (bis zu 8 pro Gerät, wie im Spiel)
create table if not exists public.players (
  name   text primary key
         check (char_length(name) between 1 and 10 and name ~ '^[A-Z0-9-]([A-Z0-9 -]*[A-Z0-9-])?$'),
  owner  uuid not null default auth.uid() references auth.users (id) on delete cascade,
  skin   text not null default 'standard' check (char_length(skin) <= 20),
  trail  text not null default 'standard' check (char_length(trail) <= 20),
  joined timestamptz not null default now()
);

-- Veröffentlichte Level
create table if not exists public.levels (
  id         bigint generated always as identity primary key,
  name       text not null
             check (char_length(name) between 1 and 18 and name ~ '^[A-Z0-9!?.-]([A-Z0-9 !?.-]*[A-Z0-9!?.-])?$'),
  creator    text not null references public.players (name) on update cascade on delete cascade,
  biome      text not null default 'stone' check (biome in ('stone', 'forest', 'ruins', 'desert', 'magic', 'space')),
  width      integer not null check (width between 100 and 2000),
  difficulty text not null check (difficulty in ('EASY', 'NORMAL', 'HARD', 'INSANE', 'DEMON')),
  layout     jsonb not null check (octet_length(layout::text) <= 600000),
  likes      integer not null default 0,
  plays      integer not null default 0,
  created    timestamptz not null default now()
);
create index if not exists levels_newest on public.levels (created desc);
-- Wer die Tabelle schon früher angelegt hat: Welt 5 (magic), Welt 6 (space) und Level bis 2000 Blöcke erlauben.
-- (Läuft auch bei einer neuen Datenbank einfach durch.)
alter table public.levels drop constraint if exists levels_biome_check;
alter table public.levels add constraint levels_biome_check
  check (biome in ('stone', 'forest', 'ruins', 'desert', 'magic', 'space'));
alter table public.levels drop constraint if exists levels_width_check;
alter table public.levels add constraint levels_width_check check (width between 100 and 2000);
alter table public.levels drop constraint if exists levels_layout_check;
alter table public.levels add constraint levels_layout_check check (octet_length(layout::text) <= 600000);
create index if not exists levels_by_creator on public.levels (creator);
-- für MOST PLAYED, MOST LIKED und NEW CREATORS (CUSTOM LEVELS)
create index if not exists levels_most_played on public.levels (plays desc);
create index if not exists levels_most_liked on public.levels (likes desc);
create index if not exists players_newest on public.players (joined desc);

-- Likes (ein Spieler liked ein Level)
create table if not exists public.likes (
  player   text not null references public.players (name) on update cascade on delete cascade,
  level_id bigint not null references public.levels (id) on delete cascade,
  created  timestamptz not null default now(),
  primary key (player, level_id)
);
create index if not exists likes_by_level on public.likes (level_id);

-- Folgen (follower folgt followed)
create table if not exists public.follows (
  follower text not null references public.players (name) on update cascade on delete cascade,
  followed text not null references public.players (name) on update cascade on delete cascade,
  created  timestamptz not null default now(),
  primary key (follower, followed),
  check (follower <> followed)
);
create index if not exists follows_by_followed on public.follows (followed);

-- Zahl der Likes eines Levels stimmt immer (zählt die Datenbank selbst)
create or replace function public.count_likes()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  if tg_op = 'INSERT' then
    update public.levels set likes = likes + 1 where id = new.level_id;
  else
    update public.levels set likes = greatest(likes - 1, 0) where id = old.level_id;
  end if;
  return null;
end;
$$;
drop trigger if exists likes_count on public.likes;
create trigger likes_count after insert or delete on public.likes
  for each row execute function public.count_likes();

-- "Wie oft gespielt": das Spiel ruft play_level(id) auf, wenn jemand PLAY drückt
create or replace function public.play_level(level bigint)
returns integer
language sql
security definer
set search_path = ''
as $$
  update public.levels set plays = plays + 1 where id = level returning plays;
$$;

-- ------------------------------------------------------------------ Rechte (Row Level Security)
alter table public.players enable row level security;
alter table public.levels enable row level security;
alter table public.likes enable row level security;
alter table public.follows enable row level security;

grant usage on schema public to anon, authenticated;
grant select on public.players, public.levels, public.likes, public.follows to anon, authenticated;
grant insert, update, delete on public.players to authenticated;
grant insert, delete on public.levels, public.likes, public.follows to authenticated;
grant usage, select on all sequences in schema public to authenticated;
revoke all on function public.play_level(bigint) from public;
grant execute on function public.play_level(bigint) to anon, authenticated;

-- Spieler: alle lesen; anlegen, umbenennen, Skin ändern und löschen nur die eigenen (höchstens 8)
drop policy if exists "players lesen" on public.players;
create policy "players lesen" on public.players for select to anon, authenticated using (true);
drop policy if exists "players anlegen" on public.players;
create policy "players anlegen" on public.players for insert to authenticated
  with check (owner = (select auth.uid())
              and (select count(*) from public.players p where p.owner = (select auth.uid())) < 8);
drop policy if exists "players aendern" on public.players;
create policy "players aendern" on public.players for update to authenticated
  using (owner = (select auth.uid())) with check (owner = (select auth.uid()));
drop policy if exists "players loeschen" on public.players;
create policy "players loeschen" on public.players for delete to authenticated
  using (owner = (select auth.uid()));

-- Level: alle lesen; veröffentlichen (höchstens 100 pro Spieler) und löschen nur eigene; ändern geht nicht
drop policy if exists "levels lesen" on public.levels;
create policy "levels lesen" on public.levels for select to anon, authenticated using (true);
drop policy if exists "levels veroeffentlichen" on public.levels;
create policy "levels veroeffentlichen" on public.levels for insert to authenticated
  with check (likes = 0 and plays = 0
              and exists (select 1 from public.players p where p.name = creator and p.owner = (select auth.uid()))
              and (select count(*) from public.levels l where l.creator = levels.creator) < 100);
drop policy if exists "levels loeschen" on public.levels;
create policy "levels loeschen" on public.levels for delete to authenticated
  using (exists (select 1 from public.players p where p.name = creator and p.owner = (select auth.uid())));

-- Likes: alle lesen; liken und Like zurücknehmen nur für eigene Spieler
drop policy if exists "likes lesen" on public.likes;
create policy "likes lesen" on public.likes for select to anon, authenticated using (true);
drop policy if exists "likes setzen" on public.likes;
create policy "likes setzen" on public.likes for insert to authenticated
  with check (exists (select 1 from public.players p where p.name = player and p.owner = (select auth.uid())));
drop policy if exists "likes loeschen" on public.likes;
create policy "likes loeschen" on public.likes for delete to authenticated
  using (exists (select 1 from public.players p where p.name = player and p.owner = (select auth.uid())));

-- Folgen: alle lesen; folgen und entfolgen nur für eigene Spieler
drop policy if exists "follows lesen" on public.follows;
create policy "follows lesen" on public.follows for select to anon, authenticated using (true);
drop policy if exists "follows setzen" on public.follows;
create policy "follows setzen" on public.follows for insert to authenticated
  with check (exists (select 1 from public.players p where p.name = follower and p.owner = (select auth.uid())));
drop policy if exists "follows loeschen" on public.follows;
create policy "follows loeschen" on public.follows for delete to authenticated
  using (exists (select 1 from public.players p where p.name = follower and p.owner = (select auth.uid())));
