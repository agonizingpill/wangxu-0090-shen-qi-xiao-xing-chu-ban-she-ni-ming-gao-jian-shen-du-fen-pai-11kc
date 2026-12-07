"""Fabricated editorial references and reviewer profiles."""


def seed(conn):
    with conn.cursor() as cur:
        cur.executemany("INSERT INTO readers VALUES(%s,%s,%s,%s) ON CONFLICT DO NOTHING",[
            ("RD-SAME","ORG-COAST",["history"],2),("RD-PRIOR","ORG-OTHER",["history"],2),
            ("RD-GOOD","ORG-SECOND",["history"],1),("RD-CRAFT","ORG-THIRD",["craft"],3),
        ])
        terms={"history":"地方旧志 码头沿革 档案年代 口述时序 街史地理",
               "craft":"板夹纺织 器具材料 榫头加工 木工年轮 木材砂纸",
               "education":"学习课堂 课后练习 问题引导 教材进度 教室讲义"}
        references=[(f"REF-{title.upper()}-{i:02}",f"{words} {words.split()[i%5]} 版本记录 {i}",title)
                    for title,words in terms.items() for i in range(12)]
        cur.executemany("INSERT INTO topic_references VALUES(%s,%s,%s) ON CONFLICT DO NOTHING",references)
