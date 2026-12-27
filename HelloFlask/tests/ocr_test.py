from ocr import extract_game_stats


def test_extract_clubhouse_scoreboard():
    image_path = "HelloFlask/static/uploads/2/IMG_4002.JPG"
    names = [
        "Mickimbert",
        "lolo_2727",
        "iLuvUrSister777",
        "Pedrinho_3747",
        "GlgrosQ007",
        "Bxuynel7",
        "closebasilik37",
        "Mochillla",
        "youprol015",
        "klok0674",
    ]

    stats = extract_game_stats(image_path, names)

    mickimbert = stats.get("Mickimbert")
    assert mickimbert is not None
    assert mickimbert["kills"] == 9
    assert mickimbert["assists"] == 2
    assert mickimbert["deaths"] == 0
    assert mickimbert["score"] == 4165


def test_extract_canal_scoreboard():
    image_path = "HelloFlask/static/uploads/2/IMG_3980.JPG"
    names = [
        "supergreml1n",
        "lolo_2727",
        "Zxki_674",
        "ttlt-MoMo-NsTeR",
        "Mickimbert",
        "Bxuynel7",
        "youprol015",
        "GlgrosQ007",
        "Dimi_pc",
    ]

    stats = extract_game_stats(image_path, names)

    assert stats
