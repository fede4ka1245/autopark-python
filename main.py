"""Консольная программа «Автопарк»."""

import argparse
import sys
from pathlib import Path

from fleet import append_vehicle, by_year, load_vehicles, search, statistics
from vehicles import VEHICLE_TYPES, Vehicle, parse_year, required_text

DEFAULT_FILE = Path(__file__).with_name("vehicles.csv")
MENU = """
  1  Показать весь автопарк
  2  Найти по марке или модели
  3  Выбрать вид транспорта и отсортировать по году
  4  Отсортировать весь автопарк по году
  5  Показать статистику по видам и возрасту
  6  Добавить транспортное средство
  0  Выйти"""


class CancelInput(Exception):
	"""Пользователь решил вернуться в меню."""


def ask(prompt, parse=required_text):
	while True:
		value = input(f"{prompt} > ").strip()

		if value == "/":
			raise CancelInput

		try:
			return parse(value)
		except ValueError as error:
			print(error)


def choose_type():
	choices = {str(i): cls for i, cls in enumerate(VEHICLE_TYPES, start=1)}

	for number, cls in choices.items():
		print(f"  {number}  {cls.kind}")

	while True:
		choice = ask("Вид транспорта")

		if choice in choices:
			return choices[choice]

		print("Выберите номер из списка.")


def enter_vehicle() -> Vehicle:
	vehicle_type = choose_type()
	brand = ask("Марка")
	model = ask("Модель")
	year = ask("Год выпуска", parse_year)

	while True:
		feature = ask(vehicle_type.column)

		try:
			return vehicle_type(brand, model, year, feature)
		except ValueError as error:
			print(error)


def show(vehicles: list[Vehicle]) -> None:
	if not vehicles:
		print("Нет подходящих записей.")
		return

	print(f"\nКоличество записей — {len(vehicles)}")

	for number, vehicle in enumerate(vehicles, start=1):
		print(f"{number:>3}. {vehicle.describe()}")


def show_statistics(vehicles: list[Vehicle]) -> None:
	kinds, ages = statistics(vehicles)
	print(f"\nВсего транспортных средств — {len(vehicles)}")

	for title, counts in [("По виду транспорта", kinds), ("По возрасту", ages)]:
		print(f"\n{title}")

		for name, count in counts.items():
			print(f"  {name:<24} {count:>4}")


def run(path: Path) -> None:
	vehicles = load_vehicles(path)
	print(f"АВТОПАРК  |  {path}")
	print(f"Загружено записей — {len(vehicles)}. Для отмены ввода введите /.")

	while True:
		print(MENU)
		choice = input("\nНомер действия > ").strip()

		try:
			if choice == "0":
				return
			elif choice == "1":
				show(vehicles)
			elif choice == "2":
				show(search(vehicles, ask("Марка или модель")))
			elif choice == "3":
				show(by_year(vehicles, choose_type()))
			elif choice == "4":
				show(by_year(vehicles))
			elif choice == "5":
				show_statistics(vehicles)
			elif choice == "6":
				vehicle = enter_vehicle()
				append_vehicle(path, vehicle)
				vehicles.append(vehicle)
				print(f"Сохранено в CSV — {vehicle.describe()}")
			else:
				print("Введите номер действия от 0 до 6.")
		except CancelInput:
			print("Ввод отменён.")


def main() -> int:
	parser = argparse.ArgumentParser(description="Учёт транспортных средств в CSV.")
	parser.add_argument("--file", type=Path, default=DEFAULT_FILE, help="Путь к CSV автопарка")
	args = parser.parse_args()

	try:
		run(args.file)
	except (EOFError, KeyboardInterrupt):
		print("\nРабота завершена.")
	except (OSError, ValueError) as error:
		print(f"Ошибка при работе с файлом «{args.file}». {error}", file=sys.stderr)
		return 1

	return 0


if __name__ == "__main__":
	sys.exit(main())
