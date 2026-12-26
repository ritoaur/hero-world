-- The drills' own database, hero_drills. Its user (hero_drills) owns these tables and has no rights on the tables of any other database.
-- Can be run again at any time: it adds what is missing and keeps every row.
create table if not exists drill (
  id uuid primary key, run text not null, fault text not null, seed int not null, box text not null, model text not null, seen text not null,      -- run: live, trial or test. seen: what a visitor saw at the alert
  alerted timestamptz not null, ended timestamptz, result text, steps int not null default 0);
alter table drill add column if not exists cause text;                      -- what was really broken and what mends it. For the Desk only: the heroes never see it
alter table drill drop constraint if exists drill_result_check;
alter table drill add constraint drill_result_check check (result in ('mended', 'not mended', 'called off', 'nobody came'));      -- nobody came: the heroes had other plans. It has no steps and counts neither way
create table if not exists step (
  drill uuid not null references drill on delete cascade, n int not null, at timestamptz not null, hero text not null,
  shown text not null, why text not null, say text not null, action text not null, detail jsonb not null, answer text not null, page text, seconds real not null,        -- shown: all they knew when they chose. page: what a visitor saw afterwards, after a repair
  primary key (drill, n));
do $$ begin                                                                 -- the first shape of review had a row for each step; it was never used. With a row in it this stops
  if exists (select from information_schema.columns where table_schema = current_schema() and table_name = 'review' and column_name = 'good') then
    if exists (select from review) then raise exception 'the old review table has rows: move them first'; end if;
    drop table review;
  end if; end $$;
create table if not exists review (                                         -- one mark for each drill, set on the Desk
  drill uuid primary key references drill on delete cascade, kind text not null check (kind in ('all good', 'wrong turn', 'not usable')),
  n int, better text, detail jsonb, note text, at timestamptz not null default now(),                      -- n: the step of the wrong turn. better: the right move, detail: what it needs
  foreign key (drill, n) references step on delete cascade, check ((kind = 'wrong turn') = (n is not null)), check (better is null or n is not null));
create index if not exists drill_time on drill (alerted desc);
