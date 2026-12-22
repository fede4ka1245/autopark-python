"""Загрузка, дозапись и обработка записей автопарка."""

import csv
from collections import Counter
from pathlib import Path

from vehicles import AGE_GROUPS, VEHICLE_TYPES, Vehicle

TYPES_BY_NAME = {cls.kind.casefold(): cls for cls in VEHICLE_TYPES}
FEATURES = [cls.column for cls in VEHICLE_TYPES]
COLUMNS = ["Тип", "Марка", "Модель", "Год", *FEATURES]


def vehicle_from_row(row: dict) -> Vehicle:
	if None in row or None in row.values():
		raise ValueError("Число полей не совпадает с заголовком.")

	vehicle_type = TYPES_BY_NAME.get(row["Тип"].strip().casefold())

	if vehicle_type is None:
		raise ValueError(f"Неизвестный тип транспорта «{row['Тип']}».")

	for column in FEATURES:
		if column != vehicle_type.column and row[column].strip():
			raise ValueError(f"Для типа «{vehicle_type.kind}» поле «{column}» должно быть пустым.")

	return vehicle_type(row["Марка"], row["Модель"], row["Год"], row[vehicle_type.column])


def load_vehicles(path: Path) -> list[Vehicle]:
	if not path.exists() or path.stat().st_size == 0:
		return []

	vehicles = []

	with path.open(encoding="utf-8-sig", newline="") as stream:
		reader = csv.DictReader(stream, delimiter=";", strict=True)

		try:
			if reader.fieldnames != COLUMNS:
				raise ValueError("Проверьте заголовок CSV. Ожидается " + ";".join(COLUMNS))

			for row in reader:
				try:
					vehicles.append(vehicle_from_row(row))
				except ValueError as error:
					raise ValueError(f"Строка {reader.line_num}. {error}") from error
		except csv.Error as error:
			raise ValueError(f"Нарушена структура CSV после строки {reader.line_num}.") from error
		except UnicodeDecodeError as error:
			raise ValueError("Сохраните CSV в кодировке UTF-8.") from error

	return vehicles


def append_vehicle(path: Path, vehicle: Vehicle) -> None:
	"""Проверить существующий CSV и дописать одну запись без перезаписи файла."""
	load_vehicles(path)
	empty = not path.exists() or path.stat().st_size == 0
	needs_newline = False

	if not empty:
		# Некоторые редакторы не ставят перевод строки после последней записи.
		with path.open("rb") as stream:
			stream.seek(-1, 2)
			needs_newline = stream.read(1) not in (b"\r", b"\n")

	row = {
		"Тип": vehicle.kind,
		"Марка": vehicle.brand,
		"Модель": vehicle.model,
		"Год": vehicle.year,
		vehicle.column: vehicle.feature_value(),
	}

	with path.open("a", encoding="utf-8", newline="") as stream:
		writer = csv.DictWriter(stream, fieldnames=COLUMNS, delimiter=";", lineterminator="\n")

		if empty:
			writer.writeheader()
		elif needs_newline:
			stream.write("\n")

		writer.writerow(row)


def search(vehicles: list[Vehicle], query: str) -> list[Vehicle]:
	needle = query.strip().casefold()
	return [v for v in vehicles if needle in f"{v.brand} {v.model}".casefold()]


def by_year(vehicles: list[Vehicle], vehicle_type=None) -> list[Vehicle]:
	if vehicle_type is not None:
		vehicles = [v for v in vehicles if isinstance(v, vehicle_type)]

	return sorted(vehicles, key=lambda v: v.year)


def statistics(vehicles: list[Vehicle]) -> tuple[dict, dict]:
	kinds = Counter(v.kind for v in vehicles)
	ages = Counter(v.age_group() for v in vehicles)
	return (
		{cls.kind: kinds[cls.kind] for cls in VEHICLE_TYPES},
		{group: ages[group] for group in AGE_GROUPS},
	)
