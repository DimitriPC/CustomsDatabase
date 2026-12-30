from ocr import extract_game_stats, _match_usernames, _assign_detected_team_sides


def test_username_matching_rejects_unknown_and_duplicate_lines():
    lines = {
        "name": {
            "text": "totally unrelated",
            "left": 0,
            "top": 10,
            "right": 100,
            "bottom": 20,
            "center_y": 15,
        }
    }

    assert _match_usernames(lines, ["validUsername1", "validUsername2"]) == {}


def test_username_matching_does_not_assign_one_line_to_two_users():
    line = {
        "text": "validUsername1",
        "left": 0,
        "top": 10,
        "right": 100,
        "bottom": 20,
        "center_y": 15,
    }
    lines = {"only-line": line}

    matches = _match_usernames(
        lines,
        ["validUsername1", "validUsername"]
    )

    assert list(matches) == ["validUsername1"]


def test_detected_names_are_split_as_five_vs_five():
    detected = [
        ("first1", 100),
        ("first2", 120),
        ("first3", 140),
        ("first4", 160),
        ("second1", 220),
        ("second2", 240),
    ]

    players = _assign_detected_team_sides(detected)

    assert [player["team"] for player in players] == [1, 1, 1, 2, 2, 2]
    assert [player["slot"] for player in players] == [1, 2, 3, 1, 2, 3]


def test_detected_team_names_use_sequential_slots():
    detected = [
        ("first1", 100),
        ("first2", 120),
        ("first4", 160),
        ("first5", 180),
        ("second1", 220),
        ("second2", 240),
    ]

    players = _assign_detected_team_sides(detected)

    assert [player["slot"] for player in players if player["team"] == 1] == [1, 2, 3]
    assert [player["slot"] for player in players if player["team"] == 2] == [1, 2, 3]


def test_odd_number_of_detected_names_keeps_team_one_five_slots():
    detected = [
        ("blue1", 100),
        ("blue2", 120),
        ("blue3", 140),
        ("blue4", 160),
        ("blue5", 180),
        ("orange1", 220),
        ("orange2", 240),
        ("orange3", 260),
        ("orange4", 280),
    ]

    players = _assign_detected_team_sides(detected)

    assert [player["name"] for player in players if player["team"] == 1] == [
        "blue1",
        "blue2",
        "blue3",
        "blue4",
        "blue5",
    ]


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
    assert mickimbert["assists"] == 0
    assert mickimbert["deaths"] == 2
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


def test_extract_clubhouse_dim_names():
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

    assert len(stats) == 10
    assert stats["Mickimbert"]["score"] == 4165
    assert stats["lolo_2727"]["score"] == 3815
    assert stats["iLuvUrSister777"]["score"] == 3814
    assert stats["Pedrinho_3747"]["score"] == 3315
    assert stats["GlgrosQ007"]["score"] == 3240
    assert stats["Bxuynel7"]["score"] == 1840
    assert stats["closebasilik37"]["score"] == 1700
    assert stats["Mochillla"]["score"] == 1510
    assert stats["youprol015"]["score"] == 1370
    assert stats["klok0674"]["score"] == 1285
