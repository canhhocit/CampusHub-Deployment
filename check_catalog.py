"""Compare read models on the isolated QA stack with PostgreSQL."""
from check_qa import api,sql
from check_rental import expect

def main():
    expect("QA","database","campushub_qa",sql("select current_database()"))
    lockers = api("Danh sách tủ","GET","lockers?size=50")["content"]
    expected = sql("""select l.id,count(c.id),count(*) filter(where c.status='AVAILABLE'),
        count(*) filter(where c.status='OCCUPIED') from lockers l left join compartments c on l.id=c.locker_id
        group by l.id order by 1""")
    observed = sorted((l["id"],l["totalCompartments"],l["availableCompartments"],l["occupiedCompartments"]) for l in lockers)
    expect("Đếm ngăn kể cả tủ trống","Tủ | tổng | trống | có hàng",expected,
           "\n".join("|".join(map(str,x)) for x in observed))
    products=api("Sản phẩm","GET","products?size=50")["content"]
    counts=sql("""select p.id,count(i.id) from products p left join product_images i on i.product_id=p.id
              where p.status='ACTIVE' group by p.id order by 1""")
    expect("Ảnh chi tiết","Mã tin | số ảnh",counts,"\n".join(
        str(p["id"])+"|"+str(len(p.get("detailImageUrls") or [])) for p in sorted(products,key=lambda p:p["id"])))

if __name__=="__main__":
    main()
