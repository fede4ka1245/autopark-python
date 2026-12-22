"""Проверки работают с временными файлами и не меняют учебный CSV."""

import unittest
from contextlib import redirect_stdout
from datetime import date
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fleet import COLUMNS, append_vehicle, by_year, load_vehicles, search, statistics
from main import run
from vehicles import AGE_GROUPS, Bus, Car, Motorcycle, Truck, Vehicle


class VehicleTests(unittest.TestCase):
	def test_different_features_in_common_description(self):
		examples = [
			(Car("LADA", "Vesta", 2022, "Седан"), "Кузов: Седан"),
			(Truck("ГАЗ", "3302", 2012, 1500), "Грузоподъёмность (кг): 1500"),
			(Bus("ПАЗ", "3205", 2023, 25), "Пассажирских мест: 25"),
			(Motorcycle("Honda", "CB500F", 2021, 471), "Объём двигателя (см³): 471"),
		]

		for vehicle, expected in examples:
			with self.subTest(kind=vehicle.kind):
				self.assertIsInstance(vehicle, Vehicle)
				self.assertIn(expected, vehicle.describe())

	def test_age_boundaries(self):
		year = date.today().year
		ages = [0, 5, 6, 10, 11]
		vehicles = [Car("А", "Б", year - age, "Седан") for age in ages]
		expected = [AGE_GROUPS[i] for i in [0, 0, 1, 1, 2]]
		self.assertEqual([v.age_group() for v in vehicles], expected)

	def test_invalid_values(self):
		cases = [
			(Car, "  ", "Vesta", 2022, "Седан"),
			(Car, "LADA", "Vesta", 2022, ""),
			(Car, "LADA", "Vesta", date.today().year + 1, "Седан"),
			(Truck, "ГАЗ", "3302", 2012, -1),
			(Bus, "ПАЗ", "3205", 2023, "2.5"),
			(Motorcycle, "Honda", "CB500F", 2021, 0),
		]

		for cls, *values in cases:
			with self.subTest(values=values), self.assertRaises(ValueError):
				cls(*values)


class ProcessingTests(unittest.TestCase):
	def setUp(self):
		self.newer = Truck("КАМАЗ", "65115", 2019, 15000)
		self.older = Truck("ГАЗ", "3302", 2012, 1500)
		self.car = Car("LADA", "Vesta", 2022, "Седан")
		self.fleet = [self.newer, self.car, self.older]

	def test_search_substrings_and_case(self):
		self.assertEqual(search(self.fleet, " камаз "), [self.newer])
		self.assertEqual(search(self.fleet, "esT"), [self.car])
		self.assertEqual(search(self.fleet, "несуществующая марка"), [])

	def test_filter_and_sort_without_changing_original(self):
		self.assertEqual(by_year(self.fleet, Truck), [self.older, self.newer])
		self.assertEqual(by_year(self.fleet), [self.older, self.newer, self.car])
		self.assertEqual(self.fleet, [self.newer, self.car, self.older])

	def test_statistics_include_empty_groups(self):
		kinds, ages = statistics(self.fleet)
		self.assertEqual(kinds, {Car.kind: 1, Truck.kind: 2, Bus.kind: 0, Motorcycle.kind: 0})
		self.assertEqual(sum(ages.values()), 3)
		self.assertEqual(statistics([])[1], dict.fromkeys(AGE_GROUPS, 0))


class CsvTests(unittest.TestCase):
	def setUp(self):
		temp = TemporaryDirectory()
		self.addCleanup(temp.cleanup)
		self.path = Path(temp.name) / "автопарк.csv"
		self.header = ";".join(COLUMNS) + "\n"

	def test_all_types_round_trip_and_csv_quoting(self):
		vehicles = [
			Car('Авто; "Тест"', "А1", 2022, "Седан"),
			Truck("ГАЗ", "3302", 2012, 1500),
			Bus("ПАЗ", "3205", 2023, 25),
			Motorcycle("Honda", "CB500F", 2021, 471),
		]

		for vehicle in vehicles:
			append_vehicle(self.path, vehicle)

		loaded = load_vehicles(self.path)
		self.assertEqual([type(v) for v in loaded], [Car, Truck, Bus, Motorcycle])
		self.assertEqual([vars(v) for v in loaded], [vars(v) for v in vehicles])
		self.assertEqual(self.path.read_text(encoding="utf-8").count(self.header), 1)

	def test_bom_and_missing_last_newline(self):
		data = self.header + "Автобус;ПАЗ;3205;2023;;;25;"
		self.path.write_bytes(data.encode("utf-8-sig"))
		append_vehicle(self.path, Truck("ГАЗ", "3302", 2012, 1500))
		self.assertTrue(self.path.read_bytes().startswith(data.encode("utf-8-sig") + b"\n"))
		self.assertEqual([v.model for v in load_vehicles(self.path)], ["3205", "3302"])

	def test_bad_header_blocks_append(self):
		original = b"brand,model\nLADA,Vesta\n"
		self.path.write_bytes(original)

		with self.assertRaisesRegex(ValueError, "заголовок"):
			append_vehicle(self.path, Truck("ГАЗ", "3302", 2012, 1500))

		self.assertEqual(self.path.read_bytes(), original)

	def test_invalid_rows_report_line(self):
		rows = [
			"Катер;А;Б;2020;;;;",
			"Грузовик;А;Б;2020;;-1;;",
			"Автобус;А;Б;2020",
			"Автобус;А;Б;2020;;12;25;",
		]

		for row in rows:
			self.path.write_text(self.header + row, encoding="utf-8")

			with self.subTest(row=row), self.assertRaisesRegex(ValueError, "Строка 2"):
				load_vehicles(self.path)

	def test_rejected_input_retries_only_payload(self):
		answers = ["6", "2", "ГАЗ", "Валдай", "2022", "-1", "5000", "0"]

		with patch("builtins.input", side_effect=answers), redirect_stdout(StringIO()):
			run(self.path)

		vehicles = load_vehicles(self.path)
		self.assertEqual(len(vehicles), 1)
		self.assertEqual(vehicles[0].payload_kg, 5000)

	def test_cancel_does_not_create_file(self):
		answers = ["6", "2", "ГАЗ", "Валдай", "2022", "-1", "/", "0"]

		with patch("builtins.input", side_effect=answers), redirect_stdout(StringIO()):
			run(self.path)

		self.assertFalse(self.path.exists())


if __name__ == "__main__":
	unittest.main()
