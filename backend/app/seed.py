from argon2 import PasswordHasher

from .db import engine, env, query


def seed():
    with engine.begin() as c:
        if not query(
            c,
            "insert into simulation(id) values(1) on conflict do nothing returning id",
        ).first():
            return
        for prefix, role in [("ADMIN", "Administrator"), ("VIEWER", "Viewer")]:
            query(
                c,
                "insert into users(email,password,role) values(:e,:p,:r)",
                e=env[prefix + "_EMAIL"].lower(),
                p=PasswordHasher().hash(env[prefix + "_PASSWORD"]),
                r=role,
            )
        for m, w, k in [
            ("latency", 100, 200),
            ("bandwidth", 80, 95),
            ("loss", 2, 5),
            ("cpu", 80, 95),
            ("memory", 85, 95),
            ("offline", 0, 0.5),
        ]:
            query(
                c,
                "insert into alert_rules(name,metric,warning,critical) values(:n,:m,:w,:k)",
                n=m.title(),
                m=m,
                w=w,
                k=k,
            )
        for i, t in enumerate(
            ["Router"] * 25
            + ["Switch"] * 35
            + ["Server"] * 30
            + ["Firewall"] * 15
            + ["Access Point"] * 15,
            1,
        ):
            city = ["Bengaluru", "Hyderabad", "Chennai", "Mumbai", "Pune"][i % 5]
            query(
                c,
                "insert into devices(name,type,ip,mac,location,manufacturer,uptime,last_seen) values(:n,:t,:ip,:mac,:city,:vendor,:up,now())",
                n=f"{city[:3].upper()}-{t.replace(' ', '')}-{i:03}",
                t=t,
                ip=f"10.{i % 5}.0.{i}",
                mac=f"02:00:00:01:00:{i:02x}",
                city=city,
                vendor={
                    "Server": "Dell",
                    "Firewall": "Fortinet",
                    "Access Point": "Aruba",
                }.get(t, "Cisco"),
                up=86400 * i,
            )
        query(
            c,
            "select setseed(:seed)",
            seed=(int(env.get("SEED", 42)) % 100000) / 100000,
        )
        query(
            c,
            """insert into network_metrics
 select id,now()-i*interval '1 minute',14+id%21+wave*7+random()*9,35+id%30+wave*12+random()*5,
 case when ok then (0.22+wave*0.12+random()*0.3) else 100 end,22+id%30+wave*11,42+id%26+wave*6,ok
 from (select id,i,sin(i/19.)+sin(i/6.)*.36 wave,(i+id*37)%1379>1 ok from devices cross join generate_series(1,1440)i) s""",
        )


if __name__ == "__main__":
    seed()
