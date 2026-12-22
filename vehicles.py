"""Классы транспортных средств и общие правила проверки данных."""

from abc import ABC, abstractmethod
from datetime import date
from typing import Union

AGE_GROUPS = ("До 5 лет включительно", "6–10 лет", "Старше 10 лет")
MIN_YEAR = 1880


def required_text(value: str) -> str:
	if not isinstance(value, str) or not value.strip():
		raise ValueError("Поле не может быть пустым.")

	if not value.isprintable():
		raise ValueError("Введите текст в одну строку без управляющих символов.")

	return value.strip()


def positive_int(value: Union[str, int]) -> int:
	text = str(value).strip()
	number = int(text) if text.isdecimal() else 0

	if number == 0:
		raise ValueError("Введите целое число больше нуля.")

	return number


def parse_year(value: Union[str, int]) -> int:
	year = positive_int(value)
	current_year = date.today().year

	if not MIN_YEAR <= year <= current_year:
		raise ValueError(f"Год выпуска должен быть от {MIN_YEAR} до {current_year}.")

	return year


class Vehicle(ABC):
	"""Общие данные и поведение всех транспортных средств."""

	kind: str
	column: str

	def __init__(self, brand, model, year):
		self.brand = required_text(brand)
		self.model = required_text(model)
		self.year = parse_year(year)

	def age_group(self) -> str:
		age = date.today().year - self.year

		if age <= 5:
			return AGE_GROUPS[0]
		elif age <= 10:
			return AGE_GROUPS[1]
		else:
			return AGE_GROUPS[2]

	@abstractmethod
	def feature_value(self) -> Union[str, int]:
		"""Вернуть характеристику, которая зависит от вида транспорта."""

	def describe(self) -> str:
		return (
			f"{self.brand} {self.model}, {self.year} г. | {self.kind} | "
			f"{self.column}: {self.feature_value()} | {self.age_group()}"
		)


class Car(Vehicle):
	kind = "Легковой автомобиль"
	column = "Кузов"

	def __init__(self, brand, model, year, body):
		super().__init__(brand, model, year)
		self.body = required_text(body)

	def feature_value(self) -> str:
		return self.body


class Truck(Vehicle):
	kind = "Грузовик"
	column = "Грузоподъёмность (кг)"

	def __init__(self, brand, model, year, payload_kg):
		super().__init__(brand, model, year)
		self.payload_kg = positive_int(payload_kg)

	def feature_value(self) -> int:
		return self.payload_kg


class Bus(Vehicle):
	kind = "Автобус"
	column = "Пассажирских мест"

	def __init__(self, brand, model, year, seats):
		super().__init__(brand, model, year)
		self.seats = positive_int(seats)

	def feature_value(self) -> int:
		return self.seats


class Motorcycle(Vehicle):
	kind = "Мотоцикл"
	column = "Объём двигателя (см³)"

	def __init__(self, brand, model, year, engine_cc):
		super().__init__(brand, model, year)
		self.engine_cc = positive_int(engine_cc)

	def feature_value(self) -> int:
		return self.engine_cc


VEHICLE_TYPES = (Car, Truck, Bus, Motorcycle)
