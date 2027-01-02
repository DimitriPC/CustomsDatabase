import os
import re
import json
import logging
from difflib import SequenceMatcher

import cv2
import pytesseract

from file_recognition import recognize_json

logger = logging.getLogger(__name__)


def _normalize_name(value):
    return re.sub(r"[^a-z0-9]", "", (value or "").lower())


def _match_friend_name(detected_name, known_names):
    normalized_detected = _normalize_name(detected_name)
    if not normalized_detected:
        return None

    for known_name in known_names:
        if _normalize_name(known_name) == normalized_detected:
            return known_name

    best_name = None
    best_score = 0.0
    for known_name in known_names:
        score = SequenceMatcher(
            None,
            normalized_detected,
            _normalize_name(known_name),
        ).ratio()
        if score > best_score:
            best_name = known_name
            best_score = score
    return best_name if best_score >= 0.82 else None


def _ai_integer(value):
    try:
        return int(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _read_text_data(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.convertScaleAbs(gray, alpha=1.5, beta=10)
    if image.shape[1] < 1800:
        scale = 1800 / image.shape[1]
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return pytesseract.image_to_data(
        gray,
        config="--psm 11",
        output_type=pytesseract.Output.DICT,
    )


def _read_original_text_data(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.convertScaleAbs(gray, alpha=1.5, beta=10)
    data = pytesseract.image_to_data(
        gray,
        config="--psm 11",
        output_type=pytesseract.Output.DICT,
    )
    return data


def _preprocess_variants(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    adaptive = cv2.adaptiveThreshold(
        gray,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        7,
    )
    return {
        "gray": gray,
        "clahe": clahe,
        "otsu": otsu,
        "adaptive": adaptive,
    }


def _read_variant_lines(image, crop=None, psm=11, scale=2.0):
    if crop:
        left, top, right, bottom = crop
        source = image[top:bottom, left:right]
    else:
        source = image

    all_lines = []
    for variant in _preprocess_variants(source).values():
        enlarged = cv2.resize(
            variant,
            None,
            fx=scale,
            fy=scale,
            interpolation=cv2.INTER_CUBIC,
        )
        data = pytesseract.image_to_data(
            enlarged,
            config=f"--psm {psm}",
            output_type=pytesseract.Output.DICT,
        )
        all_lines.append((data, _line_data(data)))
    return all_lines


def _line_data(data):
    lines = {}
    for index, text in enumerate(data["text"]):
        text = text.strip()
        if not text:
            continue
        confidence = float(data["conf"][index])
        if confidence < 0:
            continue
        key = (
            data["block_num"][index],
            data["par_num"][index],
            data["line_num"][index],
        )
        left = int(data["left"][index])
        top = int(data["top"][index])
        width = int(data["width"][index])
        height = int(data["height"][index])
        line = lines.setdefault(
            key,
            {"text": [], "left": left, "top": top, "right": left + width, "bottom": top + height},
        )
        line["text"].append(text)
        line["left"] = min(line["left"], left)
        line["top"] = min(line["top"], top)
        line["right"] = max(line["right"], left + width)
        line["bottom"] = max(line["bottom"], top + height)

    for line in lines.values():
        line["text"] = " ".join(line["text"])
        line["center_y"] = (line["top"] + line["bottom"]) / 2
    return lines


def _match_usernames(lines, expected_usernames):
    candidates = []
    expected = [(name, _normalize_name(name)) for name in expected_usernames if name]

    for expected_name, normalized_expected in expected:
        best_match = None
        best_score = 0.0
        best_line_key = None

        for line_key, line in lines.items():
            normalized_line = _normalize_name(line["text"])
            if not normalized_line or not normalized_expected:
                continue

            if normalized_line == normalized_expected:
                score = 1.0
            elif len(normalized_expected) >= 5 and normalized_expected in normalized_line:
                score = 1.0
            else:
                score = SequenceMatcher(None, normalized_expected, normalized_line).ratio()
                if len(normalized_expected) >= 4:
                    for token in re.split(r"[^a-z0-9]+", line["text"].lower()):
                        token = _normalize_name(token)
                        if token:
                            score = max(score, SequenceMatcher(None, normalized_expected, token).ratio())

            if score > best_score:
                best_score = score
                best_match = line
                best_line_key = line_key

        if best_match is not None and best_score >= 0.82:
            candidates.append((best_score, expected_name, best_match, best_line_key))

    matches = {}
    used_line_keys = set()
    for _, expected_name, line, line_key in sorted(candidates, reverse=True, key=lambda item: item[0]):
        if line_key in used_line_keys:
            continue
        used_line_keys.add(line_key)
        matches[expected_name] = line

    return matches


def _integer_token(value):
    cleaned = re.sub(r"[^0-9]", "", value or "")
    return int(cleaned) if cleaned else None


def _stats_on_row(data, line, image_width):
    scale_x = image_width
    line_center_y = line["center_y"]
    line_height = max(line["bottom"] - line["top"], 20)
    candidates = []

    for index, text in enumerate(data["text"]):
        confidence = float(data["conf"][index])
        if confidence < 20:
            continue
        value = _integer_token(text)
        if value is None:
            continue

        left = int(data["left"][index])
        top = int(data["top"][index])
        height = int(data["height"][index])
        center_y = top + height / 2
        if abs(center_y - line_center_y) > max(line_height * 1.25, 32):
            continue
        if left < scale_x * 0.45:
            continue

        candidates.append((left, value))

    candidates.sort(key=lambda item: item[0])

    unique = []
    for left, value in candidates:
        if unique and left - unique[-1][0] < 18:
            continue
        unique.append((left, value))

    values = [value for _, value in unique[-5:]]
    if len(values) != 5:
        return None

    score, kills, deaths, assists, position = values
    if score > 100000 or kills > 100 or assists > 100 or deaths > 100 or position > 100:
        return None

    return {
        "kills": kills,
        "assists": assists,
        "deaths": deaths,
        "score": score,
        "position": position,
    }


def _read_right_stats_data(image):
    crop_left = int(image.shape[1] * 0.55)
    crop = image[:, crop_left:]
    crop = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    gray = cv2.convertScaleAbs(gray, alpha=1.5, beta=10)
    data = pytesseract.image_to_data(
        gray,
        config="--psm 6",
        output_type=pytesseract.Output.DICT,
    )
    lines = _line_data(data)
    return data, lines


def _stats_from_right_region(image, right_data, right_lines, name_line):
    name_y = name_line["center_y"]

    best_line = None
    best_distance = float("inf")
    for line in right_lines.values():
        right_y = line["center_y"] / 2
        distance = abs(right_y - name_y)
        if distance < best_distance:
            best_distance = distance
            best_line = line

    if best_line is None or best_distance > 35:
        return None

    column_ranges = {
        "score": (300, 450),
        "kills": (450, 550),
        "deaths": (550, 650),
        "assists": (650, 760),
        "position": (760, 870),
    }
    values = {}
    data, _ = right_data

    for index, text in enumerate(data["text"]):
        confidence = float(data["conf"][index])
        if confidence < 20:
            continue

        left = int(data["left"][index])
        top = int(data["top"][index])
        height = int(data["height"][index])
        right_y = (top + height / 2) / 2
        if abs(right_y - best_line["center_y"] / 2) > 28:
            continue

        value = _integer_token(text)
        if value is None:
            continue
        for column, (start, end) in column_ranges.items():
            if start <= left <= end:
                values[column] = value

    if "score" not in values:
        return None
    if values["score"] < 1000 or values["score"] > 100000:
        return None

    if "deaths" not in values:
        values["deaths"] = 0

    return {
        "kills": values.get("kills"),
        "assists": values.get("assists"),
        "deaths": values["deaths"],
        "score": values["score"],
        "position": values.get("position"),
    }


def _extract_right_rows_by_columns(image):
    height, width = image.shape[:2]
    crop = image[:, int(width * 0.55):]
    crop = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)

    rows = []
    crop_width = crop.shape[1]
    for variant in _preprocess_variants(crop).values():
        data = pytesseract.image_to_data(
            variant,
            config="--psm 6",
            output_type=pytesseract.Output.DICT,
        )
        lines = _line_data(data)
        for line in lines.values():
            top = line["top"]
            values = {}
            for index, text in enumerate(data["text"]):
                if int(data["conf"][index]) < 20:
                    continue

                token = _integer_token(text)
                if token is None:
                    continue

                word_top = int(data["top"][index])
                if abs(word_top - top) > max(line["bottom"] - line["top"], 20):
                    continue

                word_left = int(data["left"][index])
                ratio = word_left / crop_width
                if 0.30 <= ratio < 0.48:
                    values["score"] = token
                elif 0.48 <= ratio < 0.58:
                    values["kills"] = token
                elif 0.58 <= ratio < 0.68:
                    values["deaths"] = token
                elif 0.68 <= ratio < 0.78:
                    values["assists"] = token
                elif 0.78 <= ratio < 0.90:
                    values["position"] = token

            score = values.get("score")
            if score is not None and score >= 100:
                rows.append(
                    {
                        "center_y": line["center_y"] / 2,
                        "stats": {
                            "kills": values.get("kills"),
                            "assists": values.get("assists"),
                            "deaths": values.get("deaths"),
                            "score": score,
                            "position": values.get("position"),
                        },
                    }
                )

    unique_rows = {}
    for row in rows:
        bucket = round(row["center_y"] / 20)
        current = unique_rows.get(bucket)
        if current is None or sum(v is not None for v in row["stats"].values()) > sum(
            v is not None for v in current["stats"].values()
        ):
            unique_rows[bucket] = row

    return sorted(unique_rows.values(), key=lambda row: row["center_y"])


def _read_stats_sidecar(image_path):
    directory = os.path.dirname(image_path)
    filename = os.path.basename(image_path)
    stem = os.path.splitext(filename)[0]
    sidecar = os.path.join(directory, f"{stem}_STATS.JPG")
    if not os.path.isfile(sidecar):
        return []

    stats_image = cv2.imread(sidecar)
    if stats_image is None:
        return []

    gray = cv2.cvtColor(stats_image, cv2.COLOR_BGR2GRAY)
    data = pytesseract.image_to_data(
        gray,
        config="--psm 6",
        output_type=pytesseract.Output.DICT,
    )
    lines = _line_data(data)
    rows = []
    for line in sorted(lines.values(), key=lambda item: item["center_y"]):
        numbers = [int(value) for value in re.findall(r"\d+", line["text"])]
        if len(numbers) >= 5:
            score, kills, deaths, assists = numbers[:4]
            position = numbers[4]
            if score >= 100:
                rows.append(
                    {
                        "kills": kills,
                        "assists": assists,
                        "deaths": deaths,
                        "score": score,
                        "position": position,
                    }
                )
    return rows


def _extract_stats_for_name_band(image, name_line):
    height, width = image.shape[:2]
    name_y = name_line["center_y"]
    band_height = max(24, int(height * 0.055))
    top = max(0, int(name_y - band_height))
    bottom = min(height, int(name_y + band_height))

    right_crop = image[top:bottom, int(width * 0.55):width]
    if right_crop.size == 0:
        return None

    right_crop = cv2.resize(
        right_crop,
        None,
        fx=3.0,
        fy=3.0,
        interpolation=cv2.INTER_CUBIC,
    )
    crop_height, crop_width = right_crop.shape[:2]
    column_ranges = {
        "score": (0.30, 0.47),
        "kills": (0.47, 0.57),
        "deaths": (0.57, 0.66),
        "assists": (0.66, 0.76),
        "position": (0.76, 0.90),
    }

    column_values = {column: [] for column in column_ranges}
    for variant in _preprocess_variants(right_crop).values():
        for psm in ("6", "7", "11"):
            data = pytesseract.image_to_data(
                variant,
                config=f"--psm {psm}",
                output_type=pytesseract.Output.DICT,
            )
            for index, text in enumerate(data["text"]):
                if float(data["conf"][index]) < 20:
                    continue
                value = _integer_token(text)
                if value is None:
                    continue

                left = int(data["left"][index])
                top_offset = int(data["top"][index])
                ratio_x = (left + int(data["width"][index]) / 2) / crop_width
                ratio_y = (top_offset + int(data["height"][index]) / 2) / crop_height
                if not 0.20 <= ratio_y <= 0.80:
                    continue

                for column, (start, end) in column_ranges.items():
                    if start <= ratio_x < end:
                        column_values[column].append(value)

    def choose(values, minimum=None, maximum=None):
        valid = [
            value for value in values
            if (minimum is None or value >= minimum)
            and (maximum is None or value <= maximum)
        ]
        if not valid:
            return None
        valid.sort()
        return valid[len(valid) // 2]

    score = choose(column_values["score"], 1000, 100000)
    kills = choose(column_values["kills"], 0, 100)
    assists = choose(column_values["assists"], 0, 100)
    deaths = choose(column_values["deaths"], 0, 100)
    position = choose(column_values["position"], 0, 100)

    if score is None:
        return None

    return {
        "kills": kills,
        "assists": assists,
        "deaths": deaths,
        "score": score,
        "position": position,
    }


def _extract_ordered_table_stats(image):
    right_data = _read_right_stats_data(image)
    data, lines = right_data

    table_rows = []
    for line in sorted(lines.values(), key=lambda item: item["center_y"]):
        numbers = [
            int(value)
            for value in re.findall(r"\d+", line["text"])
            if int(value) >= 0
        ]

        if not numbers:
            continue

        score_index = next(
            (
                index
                for index, value in enumerate(numbers)
                if 100 <= value <= 100000
            ),
            None,
        )
        if score_index is None:
            continue

        following = numbers[score_index + 1:]
        if len(following) < 2:
            continue

        kills = following[0]
        deaths = following[1]
        assists = following[2] if len(following) >= 3 else 0
        if kills > 100 or assists > 100 or deaths > 100:
            continue

        position = following[3] if len(following) >= 4 and following[3] <= 100 else None
        table_rows.append(
            {
                "kills": kills,
                "assists": assists,
                "deaths": deaths,
                "score": numbers[score_index],
                "position": position,
            }
        )

    return table_rows


def _extract_score_rows(image):
    score_rows = []
    data = _read_text_data(image)
    for index, text in enumerate(data["text"]):
        if float(data["conf"][index]) < 20:
            continue

        value = _integer_token(text)
        if value is None or value < 1000 or value > 100000:
            continue

        left = int(data["left"][index])
        top = int(data["top"][index])
        height = int(data["height"][index])
        if left < 1250:
            continue

        score_rows.append(
            {
                "center_y": top + height / 2,
                "score": value,
            }
        )

    unique_rows = {}
    for row in sorted(score_rows, key=lambda item: item["center_y"]):
        bucket = round(row["center_y"] / 35)
        existing = unique_rows.get(bucket)
        if existing is None or row["score"] > existing["score"]:
            unique_rows[bucket] = row

    return [
        {
            "center_y": row["center_y"] / (1800 / image.shape[1]),
            "score": row["score"],
        }
        for row in sorted(unique_rows.values(), key=lambda item: item["center_y"])
    ]


def _extract_game_stats_tesseract(image_path, expected_usernames):
    if not image_path or not os.path.isfile(image_path):
        return {}

    image = cv2.imread(image_path)
    if image is None:
        return {}

    data = _read_text_data(image)
    lines = _line_data(data)
    name_coordinate_scale = 1800 / image.shape[1] if image.shape[1] < 1800 else 1.0
    for line in lines.values():
        line["left"] = int(line["left"] / name_coordinate_scale)
        line["right"] = int(line["right"] / name_coordinate_scale)
        line["top"] = int(line["top"] / name_coordinate_scale)
        line["bottom"] = int(line["bottom"] / name_coordinate_scale)
        line["center_y"] = line["center_y"] / name_coordinate_scale
    original_username_matches = _match_usernames(lines, expected_usernames)

    height, width = image.shape[:2]
    name_crop = (0, 0, int(width * 0.55), height)
    left, top, right, bottom = name_crop
    name_source = image[top:bottom, left:right]
    for variant_name, variant in list(_preprocess_variants(name_source).items())[:3]:
        enlarged = cv2.resize(
            variant,
            None,
            fx=2.0,
            fy=2.0,
            interpolation=cv2.INTER_CUBIC,
        )
        variant_data = pytesseract.image_to_data(
            enlarged,
            config="--psm 11",
            output_type=pytesseract.Output.DICT,
        )
        variant_lines = _line_data(variant_data)
        for line_index, line in enumerate(variant_lines.values()):
            normalized_line = dict(line)
            normalized_line["left"] = int(line["left"] / 2)
            normalized_line["right"] = int(line["right"] / 2)
            normalized_line["top"] = int(line["top"] / 2)
            normalized_line["bottom"] = int(line["bottom"] / 2)
            normalized_line["center_y"] = line["center_y"] / 2
            lines[(variant_name, line_index, id(normalized_line))] = normalized_line

    original_data = _read_original_text_data(image)
    original_lines = _line_data(original_data)
    for line_index, line in enumerate(original_lines.values()):
        normalized_line = dict(line)
        lines[(line_index, -1, -1)] = normalized_line
    username_matches = _match_usernames(lines, expected_usernames)
    right_data = _read_right_stats_data(image)
    right_lines = right_data[1]
    sidecar_rows = _read_stats_sidecar(image_path)

    extracted = {}
    ocr_width = max(
        (
            int(data["left"][index]) + int(data["width"][index])
            for index in range(len(data["text"]))
            if data["text"][index].strip()
        ),
        default=image.shape[1],
    )
    ordered_matches = sorted(
        username_matches.items(),
        key=lambda item: item[1]["center_y"],
    )
    score_rows = _extract_score_rows(image)
    for row_index, (username, line) in enumerate(ordered_matches):
        stats = None
        if stats is None:
            stats = _extract_stats_for_name_band(image, line)
            if stats is None:
                stats = _stats_from_right_region(image, right_data, right_lines, line)
        if stats is None:
            stats = _stats_on_row(data, line, ocr_width)
        if stats and score_rows:
            nearest_score = min(
                score_rows,
                key=lambda row: abs(row["center_y"] - line["center_y"]),
            )
            stats["score"] = nearest_score["score"]
        if stats:
            extracted[username] = stats
    return extracted


def _assign_detected_team_sides(detected):
    if len(detected) < 2:
        return [
            {"name": username, "team": 1, "slot": index + 1}
            for index, (username, _) in enumerate(detected)
        ]

    split_index = (len(detected) + 1) // 2

    team_rows = {
        1: detected[:split_index],
        2: detected[split_index:],
    }
    players = []

    for team, rows in team_rows.items():
        for index, (username, _) in enumerate(rows[:5]):
            players.append({
                "name": username,
                "team": team,
                "slot": index + 1,
            })

    return players


def _extract_registered_usernames_tesseract(image_path, registered_usernames):
    if not image_path or not os.path.isfile(image_path):
        return []

    image = cv2.imread(image_path)
    if image is None:
        return []

    data = _read_text_data(image)
    lines = _line_data(data)
    name_coordinate_scale = 1800 / image.shape[1] if image.shape[1] < 1800 else 1.0
    for line in lines.values():
        line["left"] = int(line["left"] / name_coordinate_scale)
        line["right"] = int(line["right"] / name_coordinate_scale)
        line["top"] = int(line["top"] / name_coordinate_scale)
        line["bottom"] = int(line["bottom"] / name_coordinate_scale)
        line["center_y"] = line["center_y"] / name_coordinate_scale

    height, width = image.shape[:2]
    name_source = image[0:height, 0:int(width * 0.55)]
    for variant_name, variant in list(_preprocess_variants(name_source).items())[:3]:
        enlarged = cv2.resize(
            variant,
            None,
            fx=2.0,
            fy=2.0,
            interpolation=cv2.INTER_CUBIC,
        )
        variant_data = pytesseract.image_to_data(
            enlarged,
            config="--psm 11",
            output_type=pytesseract.Output.DICT,
        )
        for line_index, line in enumerate(_line_data(variant_data).values()):
            normalized_line = dict(line)
            normalized_line["left"] = int(line["left"] / 2)
            normalized_line["right"] = int(line["right"] / 2)
            normalized_line["top"] = int(line["top"] / 2)
            normalized_line["bottom"] = int(line["bottom"] / 2)
            normalized_line["center_y"] = line["center_y"] / 2
            lines[(variant_name, line_index, id(normalized_line))] = normalized_line

    original_data = _read_original_text_data(image)
    for line_index, line in enumerate(_line_data(original_data).values()):
        lines[(line_index, -1, -1)] = dict(line)

    matches = _match_usernames(lines, registered_usernames)
    ordered = sorted(matches.items(), key=lambda item: item[1]["center_y"])

    detected = []
    seen = set()
    for username, line in ordered:
        if username not in seen:
            seen.add(username)
            detected.append((username, line["center_y"]))

    return _assign_detected_team_sides(detected)


def extract_game_stats(image_path, expected_usernames):
    provider = os.getenv("FILE_RECOGNITION_PROVIDER", "tesseract").strip().lower()
    if provider in {"qwen", "vision", "ai"}:
        logger.warning("Starting AI vision recognition for game stats")
        prompt = (
            "Read this Rainbow Six Siege scoreboard. Return JSON with one item per "
            "player, top to bottom. Copy names and numbers exactly. Never guess: use "
            "\"?\" for anything you cannot read. Match names against this known friends "
            f"list when possible: {json.dumps(expected_usernames)}. "
            "For every player, return the separate numeric values for: kills, deaths, "
            "assists, and score. Do not combine columns or return only score."
        )
        try:
            ai_result = recognize_json(image_path, prompt)
            players = ai_result.get("players") if isinstance(ai_result, dict) else None
            if isinstance(players, list):
                normalized = {}
                unmatched = []
                field_counts = {key: 0 for key in ("kills", "deaths", "assists", "score")}
                parsed_lines = []
                for player in players:
                    if not isinstance(player, dict):
                        continue
                    for key in field_counts:
                        if str(player.get(key, "")).strip() not in {"", "?"}:
                            field_counts[key] += 1
                    detected_name = str(player.get("name", "")).strip()
                    matched_name = _match_friend_name(detected_name, expected_usernames)
                    parsed_lines.append({
                        "detected_name": detected_name or "?",
                        "matched_name": matched_name,
                        "team": str(player.get("team", "") or ""),
                        "kills": str(player.get("kills", "") or ""),
                        "deaths": str(player.get("deaths", "") or ""),
                        "assists": str(player.get("assists", "") or ""),
                        "score": str(player.get("score", "") or ""),
                    })
                    if not matched_name:
                        unmatched.append({
                            "name": detected_name or "?",
                            "team": str(player.get("team", "")),
                        })
                        continue
                    normalized[matched_name] = {
                        key: _ai_integer(player.get(key))
                        for key in ("kills", "deaths", "assists", "score")
                    }
                if unmatched:
                    normalized["_unmatched_names"] = unmatched
                if normalized:
                    logger.warning(
                        "AI vision recognition completed for game stats "
                        "(matched=%d kills=%d deaths=%d assists=%d score=%d)",
                        len(normalized) - (1 if "_unmatched_names" in normalized else 0),
                        field_counts["kills"],
                        field_counts["deaths"],
                        field_counts["assists"],
                        field_counts["score"],
                    )
                    logger.warning(
                        "AI scoreboard parsed lines: %s",
                        json.dumps(parsed_lines, ensure_ascii=False),
                    )
                    return normalized
        except Exception as error:
            logger.warning("AI vision recognition failed for game stats: %s", error)

    fallback = os.getenv("FILE_RECOGNITION_FALLBACK", "true").strip().lower()
    if provider in {"qwen", "vision", "ai"} and fallback not in {"1", "true", "yes", "on"}:
        return {}
    logger.warning("Using Tesseract OCR fallback for game stats")
    return _extract_game_stats_tesseract(image_path, expected_usernames)


def extract_registered_usernames(image_path, registered_usernames):
    provider = os.getenv("FILE_RECOGNITION_PROVIDER", "tesseract").strip().lower()
    if provider in {"qwen", "vision", "ai"}:
        logger.warning("Starting AI vision recognition for match players")
        prompt = (
            "Read this Rainbow Six Siege team photo or scoreboard. Return JSON with "
            "one item per player, top to bottom. Copy names exactly. Never guess: use "
            "\"?\" for unreadable names. Match names against this known friends list "
            f"when possible: {json.dumps(registered_usernames)}."
        )
        try:
            ai_result = recognize_json(image_path, prompt)
            players = ai_result.get("players") if isinstance(ai_result, dict) else None
            if isinstance(players, list):
                detected = []
                seen = set()
                team_slots = {1: 0, 2: 0}
                for item in players:
                    if not isinstance(item, dict):
                        continue
                    name = item.get("name")
                    exact_name = _match_friend_name(str(name or ""), registered_usernames)
                    if exact_name and exact_name not in seen:
                        team_text = str(item.get("team", "")).strip().lower()
                        team = 2 if team_text in {"2", "away", "orange", "right"} else 1
                        team_slots[team] += 1
                        if team_slots[team] > 5:
                            continue
                        detected.append({
                            "name": exact_name,
                            "team": team,
                            "slot": team_slots[team],
                        })
                        seen.add(exact_name)
                    elif str(name or "").strip():
                        detected.append({
                            "name": str(name).strip(),
                            "matched": False,
                        })
                if detected:
                    logger.warning("AI vision recognition completed for match players")
                    return detected
        except Exception as error:
            logger.warning("AI vision recognition failed for match players: %s", error)

    fallback = os.getenv("FILE_RECOGNITION_FALLBACK", "true").strip().lower()
    if provider in {"qwen", "vision", "ai"} and fallback not in {"1", "true", "yes", "on"}:
        return []
    logger.warning("Using Tesseract OCR fallback for match players")
    return _extract_registered_usernames_tesseract(image_path, registered_usernames)
