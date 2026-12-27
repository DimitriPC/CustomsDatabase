import os
import re
from difflib import SequenceMatcher

import cv2
import pytesseract


def _normalize_name(value):
    return re.sub(r"[^a-z0-9]", "", (value or "").lower())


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
    matches = {}
    expected = [(name, _normalize_name(name)) for name in expected_usernames if name]

    for expected_name, normalized_expected in expected:
        best_match = None
        best_score = 0.0

        for line in lines.values():
            normalized_line = _normalize_name(line["text"])
            if not normalized_line or not normalized_expected:
                continue

            if normalized_expected in normalized_line:
                score = 1.0
            else:
                score = SequenceMatcher(None, normalized_expected, normalized_line).ratio()
                if (
                    len(normalized_expected) >= 5
                    and len(normalized_line) >= 4
                    and (
                        normalized_expected.endswith(normalized_line)
                        or normalized_line.endswith(normalized_expected)
                    )
                ):
                    score = max(score, 0.75)

                if len(normalized_expected) >= 4:
                    for token in re.split(r"[^a-z0-9]+", line["text"].lower()):
                        token = _normalize_name(token)
                        if token:
                            score = max(score, SequenceMatcher(None, normalized_expected, token).ratio())
                            if normalized_expected.endswith(token) or token.endswith(normalized_expected):
                                score = max(score, 0.75)

            if score > best_score:
                best_score = score
                best_match = line

        if best_match is not None and best_score >= 0.58:
            matches[expected_name] = best_match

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

    score, kills, assists, deaths, position = values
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
    ocr_scale = 1800 / image.shape[1] if image.shape[1] < 1800 else 1.0
    name_y = name_line["center_y"] / ocr_scale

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
        "assists": (550, 650),
        "deaths": (650, 760),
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

    if "deaths" not in values:
        values["deaths"] = 0

    return {
        "kills": values.get("kills"),
        "assists": values.get("assists"),
        "deaths": values["deaths"],
        "score": values["score"],
        "position": values.get("position"),
    }


def extract_game_stats(image_path, expected_usernames):
    if not image_path or not os.path.isfile(image_path):
        return {}

    image = cv2.imread(image_path)
    if image is None:
        return {}

    data = _read_text_data(image)
    lines = _line_data(data)
    original_data = _read_original_text_data(image)
    original_lines = _line_data(original_data)
    coordinate_scale = 1800 / image.shape[1] if image.shape[1] < 1800 else 1.0
    for line_index, line in enumerate(original_lines.values()):
        normalized_line = dict(line)
        normalized_line["left"] = int(line["left"] * coordinate_scale)
        normalized_line["right"] = int(line["right"] * coordinate_scale)
        normalized_line["top"] = int(line["top"] * coordinate_scale)
        normalized_line["bottom"] = int(line["bottom"] * coordinate_scale)
        normalized_line["center_y"] = line["center_y"] * coordinate_scale
        lines[(line_index, -1, -1)] = normalized_line
    username_matches = _match_usernames(lines, expected_usernames)
    right_data = _read_right_stats_data(image)
    right_lines = right_data[1]

    extracted = {}
    ocr_width = max(
        (
            int(data["left"][index]) + int(data["width"][index])
            for index in range(len(data["text"]))
            if data["text"][index].strip()
        ),
        default=image.shape[1],
    )
    for username, line in username_matches.items():
        stats = _stats_from_right_region(image, right_data, right_lines, line)
        if stats is None:
            stats = _stats_on_row(data, line, ocr_width)
        if stats:
            extracted[username] = stats
    return extracted
