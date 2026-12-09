from zailiprotiv import lica


def test_proposers_split_into_people_groups_and_bodies():
    assert lica.proposers("narodni poslanici mr Vladimir Đorđević, Vojislav Mihailović i Ljubinko Đurković") == [
        {"kind": "mp", "name": "Vladimir Đorđević"}, {"kind": "mp", "name": "Vojislav Mihailović"},
        {"kind": "mp", "name": "Ljubinko Đurković"}]
    assert lica.proposers("Vlada Republike Srbije") == [{"kind": "government", "name": "Vlada Republike Srbije"}]
    assert lica.proposers("10 narodnih poslanika")[0]["kind"] == "other"
    assert [g["name"] for g in lica.proposers("Poslaničke grupe Stranka slobode i pravde, SRBIJA CENTAR – SRCE i "
                                               "Ekološki ustanak")] == ["Stranka slobode i pravde", "SRBIJA CENTAR – SRCE",
                                                                        "Ekološki ustanak"]
    assert lica.proposers("narodni poslanik Đorđe Komlenskiв") == [{"kind": "mp", "name": "Đorđe Komlenski"}]


def test_passed_law_proposer_from_agenda():
    assert lica.from_agenda("Предлог закона о буџету, који је поднела Влада Републике Србије")[0]["kind"] == "government"
    assert lica.from_agenda("Предлог закона о X, који је поднео народни посланик др Угљеша Мрдић") == [
        {"kind": "mp", "name": "Uglješa Mrdić"}]


def test_representatives_from_covering_letter():
    assert lica.representatives("За представника Владе у Народној скупштини одређен је Синиша Мали, први потпредседник "
                                "Владе и министар финансија, а за поверенике Саша Стевановић.") == [
        {"name": "Siniša Mali", "post": "prvi potpredsednik Vlade i ministar finansija"}]
    assert lica.representatives("За представника предлагача одређен је народни посланик Миленко Јованов. НАРОДНИ") == [
        {"name": "Milenko Jovanov", "post": ""}]
    assert lica.representatives("Ништа о томе.") == []
