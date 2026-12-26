from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""
create table users(id serial primary key,email text unique not null,password text not null,role text not null check(role in ('Administrator','Viewer')), session_id uuid, refresh_id uuid);
create table devices(id serial primary key,name text unique not null,ip inet unique not null,mac macaddr unique not null,type text not null, manufacturer text not null,location text not null,status text not null default 'Offline' check(status in ('Online','Warning','Critical','Offline')),uptime int not null default 0,last_seen timestamptz,created timestamptz default now(),updated timestamptz default now(),state jsonb default '{}');
create table network_metrics(device_id int references devices on delete cascade,ts timestamptz not null,latency real not null check(latency>=0),bandwidth real not null check(bandwidth between 0 and 100),loss real not null check(loss between 0 and 100),cpu real not null check(cpu between 0 and 100),memory real not null check(memory between 0 and 100),available boolean not null,primary key(device_id,ts));
create index timeline on network_metrics(ts);
create table alert_rules(id serial primary key,name text unique not null,metric text not null check(metric in ('latency','bandwidth','loss','cpu','memory','offline')),warning real not null,critical real not null check(critical>warning and warning>=0),enabled boolean not null default true);
create table alerts(id serial primary key,device_id int not null references devices on delete cascade,rule_id int references alert_rules on delete set null,metric text not null,severity text not null check(severity in ('Warning','Critical')),threshold real,value real,created timestamptz default now(),acknowledged timestamptz,resolved timestamptz,updated timestamptz default now());
create unique index active on alerts(device_id,rule_id) where resolved is null;
create index incidents on alerts(device_id,created);
create table notifications(id serial primary key,user_id int references users on delete cascade,alert_id int references alerts on delete cascade,message text,seen boolean default false,created timestamptz default now());
create index inbox on notifications(user_id,id);
create table audit_logs(id bigserial primary key,user_id int references users,action text,created timestamptz default now());
create table simulation(id int primary key,step bigint default 0,updated timestamptz default now(),duration float);
create view current_devices as select d.id,name,host(ip) ip,mac::text mac,type,manufacturer,location,status,uptime,last_seen,created,updated,m.* from devices d left join lateral (select ts,latency,bandwidth,loss,cpu,memory,available from network_metrics where device_id=d.id order by ts desc limit 1)m on true;
""")


def downgrade():
    op.execute(
        "drop view current_devices; drop table notifications,alerts,alert_rules,network_metrics,devices,audit_logs,users,simulation"
    )
