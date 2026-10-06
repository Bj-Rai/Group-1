
"""Procedural unlimited question system for Zhing Nor."""
from __future__ import annotations

import hashlib
import random
from collections import deque
from typing import Iterable, Optional


def _difficulty_name(value):
    value = str(value or "Medium").strip().lower()
    return {"easy": "Easy", "medium": "Medium", "hard": "Hard"}.get(value, "Medium")


def _phase_name(value):
    text = str(value or "farm").strip().lower().replace("_", "").replace("-", "")
    if text in {"highway", "road", "roads"}:
        return "highway"
    if text in {"market", "marketplace", "shop", "shopping"}:
        return "marketplace"
    return "farm"


def _category_phase(category, fallback=()):
    text = " ".join([str(category or ""), *[str(x) for x in fallback]]).lower()
    highway_words = (
        "traffic", "road", "highway", "pedestrian", "zebra", "crossing",
        "driving", "vehicle", "sign", "speed", "seatbelt", "overtake",
    )
    market_words = (
        "market", "buy", "sell", "price", "discount", "profit", "loss",
        "budget", "money", "shopping", "change", "transaction", "quantity",
    )
    if any(word in text for word in highway_words):
        return "highway"
    if any(word in text for word in market_words):
        return "marketplace"
    return None


class QuestionManager:
    """Drop-in replacement that generates unlimited questions procedurally."""

    active_difficulty = "Medium"
    active_phase = "farm"

    def __init__(self, recent_limit=1200, seed=None):
        self.difficulty = _difficulty_name(self.__class__.active_difficulty)
        self.phase = _phase_name(self.__class__.active_phase)
        self.recent_limit = max(200, int(recent_limit))
        self._recent = deque(maxlen=self.recent_limit)
        self._recent_set = set()
        self._counter = 0
        self._rng = random.Random(seed)
        self.banks = {}  # compatibility with old question_bank.py

    def set_difficulty(self, difficulty):
        self.difficulty = _difficulty_name(difficulty)
        self.__class__.active_difficulty = self.difficulty

    def set_phase(self, phase):
        self.phase = _phase_name(phase)
        self.__class__.active_phase = self.phase

    def register_category(self, category, questions):
        # The old finite banks are intentionally ignored for generation.
        self.banks[category] = questions

    def add_questions(self, category, questions):
        self.register_category(category, questions)

    def _signature(self, q):
        payload = (
            str(q.get("question", "")).strip().lower(),
            tuple(str(x).strip().lower() for x in q.get("options", [])),
            int(q.get("correct", -1)),
            str(q.get("phase", "")),
        )
        return hashlib.sha1(repr(payload).encode("utf-8")).hexdigest()

    def _remember(self, q):
        sig = self._signature(q)
        if sig in self._recent_set:
            return
        if len(self._recent) == self._recent.maxlen:
            old = self._recent.popleft()
            self._recent_set.discard(old)
        self._recent.append(sig)
        self._recent_set.add(sig)

    def mark_asked(self, category=None, question_id=None):
        # Questions are remembered when generated, by signature.
        return None

    def reset_history(self):
        self._recent.clear()
        self._recent_set.clear()
        self._counter = 0

    def _reward(self):
        return {
            "Easy": (5, 3),
            "Medium": (8, 5),
            "Hard": (12, 8),
        }[self.difficulty]

    def _finish(self, title, question, correct_answer, wrong_answers,
                category, concept=""):
        reward_money, reward_exp = self._reward()
        seen = {str(correct_answer)}
        wrongs = []
        for value in wrong_answers:
            if str(value) not in seen:
                wrongs.append(value)
                seen.add(str(value))
            if len(wrongs) == 3:
                break
        while len(wrongs) < 3 and isinstance(correct_answer, int):
            candidate = correct_answer + self._rng.choice([-9, -7, -5, -3, -2, -1, 1, 2, 3, 5, 7, 9])
            if candidate >= 0 and str(candidate) not in seen:
                wrongs.append(candidate)
                seen.add(str(candidate))
        options = wrongs[:3] + [correct_answer]
        self._rng.shuffle(options)
        correct_idx = options.index(correct_answer)
        self._counter += 1
        return {
            "title": title,
            "question": question,
            "options": [str(x) for x in options],
            "correct": correct_idx,
            "reward_money": reward_money,
            "reward_exp": reward_exp,
            "category": str(category or "general"),
            "id": f"proc_{self._counter:08d}_{self._rng.getrandbits(64):016x}",
            "difficulty": self.difficulty,
            "phase": self.phase,
            "concept": concept,
        }

    def _generate_unique(self, phase, builder, max_attempts=80):
        self.set_phase(phase)
        for _ in range(max_attempts):
            q = builder()
            if self._signature(q) not in self._recent_set:
                self._remember(q)
                return q
        # Practically unreachable with the procedural parameter ranges.
        q = builder()
        q["question"] += f" (Variant {self._counter + 1})"
        self._remember(q)
        return q

    # ---------------- FARM ----------------
    def _farm_easy(self, category, title):
        def build():
            kind = self._rng.randrange(5)
            if kind == 0:
                a = self._rng.randint(4, 24)
                b = self._rng.randint(3, 18)
                return self._finish(title,
                    f"A farmer plants {a} rows and then {b} more. How many rows are planted in total?",
                    a + b, [a+b-2, a+b+2, a+b+4], category, "addition")
            if kind == 1:
                bags = self._rng.randint(3, 15)
                kg = self._rng.randint(2, 9)
                total = bags * kg
                return self._finish(title,
                    f"A farm has {bags} bags of seed weighing {kg} kg each. What is the total weight?",
                    total, [total-kg, total+kg, total+2], category, "multiplication")
            if kind == 2:
                litres = self._rng.randint(4, 20)
                rows = self._rng.randint(2, 8)
                total = litres * rows
                return self._finish(title,
                    f"Each crop row needs {litres} L of water. How much water is needed for {rows} rows?",
                    total, [total-litres, total+litres, total+2], category, "irrigation")
            if kind == 3:
                questions = [
                    ("Which tool is commonly used to loosen soil?", "Hoe", ["Net", "Spoon", "Pan"]),
                    ("Which farm animal can provide milk?", "Cow", ["Chicken", "Bee", "Fish"]),
                    ("What do green plants need for photosynthesis?", "Light", ["Plastic", "Metal", "Glass"]),
                    ("Which part of a plant usually absorbs water from soil?", "Roots", ["Flowers", "Fruit", "Seeds"]),
                ]
                q, a, wrong = self._rng.choice(questions)
                return self._finish(title, q, a, wrong, category, "basic agriculture")
            count = self._rng.randint(6, 30)
            crop = self._rng.choice(["carrots", "potatoes", "tomatoes", "cabbages", "onions"])
            return self._finish(title,
                f"A farmer harvests {count} {crop}. How many {crop} are harvested?",
                count, [count-1, count+1, count+2], category, "harvesting")
        return self._generate_unique("farm", build)

    def _farm_medium(self, category, title):
        def build():
            kind = self._rng.randrange(5)
            if kind == 0:
                total = self._rng.randint(60, 240)
                loss_pct = self._rng.choice([10, 15, 20, 25, 30, 35])
                remaining = total - total * loss_pct // 100
                return self._finish(title,
                    f"A farmer plants {total} seedlings. {loss_pct}% are lost to pests. How many seedlings remain?",
                    remaining, [remaining-4, remaining+4, remaining+8], category, "percentage")
            if kind == 1:
                rows = self._rng.randint(3, 10)
                litres = self._rng.randint(4, 14)
                days = self._rng.randint(2, 6)
                total = rows * litres * days
                return self._finish(title,
                    f"A field uses {litres} L of water per row each day. How much water is used for {rows} rows over {days} days?",
                    total, [total-litres, total+litres, total+rows], category, "multi-step irrigation")
            if kind == 2:
                sections = self._rng.randint(2, 8)
                per_section = self._rng.randint(4, 18)
                total = sections * per_section
                return self._finish(title,
                    f"A farm needs {per_section} kg of fertilizer per field section. How many kg are needed for {sections} sections?",
                    total, [total- per_section, total+per_section, total+5], category, "fertilizer")
            if kind == 3:
                plants = self._rng.randint(10, 30)
                per = self._rng.randint(2, 7)
                failed = self._rng.randint(2, min(8, plants-1))
                total = (plants-failed) * per
                return self._finish(title,
                    f"{plants} plants each produce {per} vegetables, but {failed} plants fail. How many vegetables are harvested?",
                    total, [total-per, total+per, total+2], category, "yield")
            used = self._rng.randint(80, 260)
            save = self._rng.choice([10, 15, 20, 25, 30])
            total = used * (100-save) // 100
            return self._finish(title,
                f"A farmer normally uses {used} L of water. A new method saves {save}%. How many litres are used now?",
                total, [total-5, total+5, total+10], category, "water conservation")
        return self._generate_unique("farm", build)

    def _farm_hard(self, category, title):
        def build():
            kind = self._rng.randrange(4)
            if kind == 0:
                fields = self._rng.randint(3, 8)
                rows = self._rng.randint(4, 10)
                plants = self._rng.randint(6, 15)
                damaged = self._rng.randint(1, min(5, plants-1))
                total = fields * rows * (plants-damaged)
                return self._finish(title,
                    f"A farm has {fields} fields with {rows} rows each. Each row has {plants} plants, but {damaged} plants per row are damaged. How many healthy plants remain?",
                    total, [total-rows, total+rows, total+fields], category, "multi-step")
            if kind == 1:
                a = self._rng.randint(5, 16)
                b = self._rng.randint(4, 14)
                ya = self._rng.randint(3, 9)
                yb = self._rng.randint(4, 10)
                la = self._rng.choice([5, 10, 15, 20])
                lb = self._rng.choice([5, 10, 15, 20])
                total = a*ya*(100-la)//100 + b*yb*(100-lb)//100
                return self._finish(title,
                    f"A farm has {a} potato beds yielding {ya} kg each and {b} carrot beds yielding {yb} kg each. Potato loss is {la}% and carrot loss is {lb}%. About how many kg are harvested?",
                    total, [total-8, total+8, total+16], category, "combined yield")
            if kind == 2:
                base = self._rng.randint(140, 360)
                p1 = self._rng.choice([10, 15, 20, 25])
                p2 = self._rng.choice([5, 8, 10, 12])
                first = base * (100-p1)//100
                final = first * (100-p2)//100
                return self._finish(title,
                    f"A field uses {base} L of water. Irrigation cuts use by {p1}%, then scheduling cuts the reduced amount by another {p2}%. About how many litres are used?",
                    final, [final-10, final+10, final+20], category, "successive percentages")
            plots = self._rng.randint(4, 9)
            per = self._rng.randint(20, 60)
            extra = self._rng.randint(2, 10)
            first_group = per + extra
            second_group = per - extra
            # This template keeps the arithmetic deterministic but nontrivial.
            return self._finish(title,
                f"Two groups of crop beds would each get {per} kg from an equal split. The first group receives {extra} kg extra. How many kg does the second group receive?",
                second_group, [second_group-1, second_group+extra, second_group+2], category, "allocation reasoning")
        return self._generate_unique("farm", build)

    # ---------------- HIGHWAY ----------------
    def _highway_easy(self, category, title):
        def build():
            location = self._rng.choice(["Thimphu", "Paro", "Punakha", "Phuentsholing", "Wangdue"] )
            speed = self._rng.choice([20, 25, 30, 35, 40, 45, 50])
            vehicle = self._rng.choice(["car", "taxi", "bus", "pickup truck", "motorcycle"])
            variant = self._rng.randrange(10)
            if variant == 0:
                return self._finish(title, "A red traffic light means you should:", "Stop",
                    ["Speed up", "Overtake", "Turn off your lights"], category, "basic road safety")
            if variant == 1:
                return self._finish(title, "A zebra crossing is mainly for:", "Pedestrians",
                    ["Parking", "Racing", "Loading goods"], category, "basic road safety")
            if variant == 2:
                return self._finish(title, "Before crossing a road, you should:", "Look both ways",
                    ["Run without looking", "Close your eyes", "Follow the fastest vehicle"], category, "basic road safety")
            if variant == 3:
                return self._finish(title, "A seat belt is used to:", "Protect occupants",
                    ["Increase speed", "Save fuel only", "Decorate the seat"], category, "basic road safety")
            if variant == 4:
                return self._finish(title, f"You are walking near a road in {location}. What should you do?",
                    "Stay alert to traffic", ["Play in the road", "Walk into moving traffic", "Ignore vehicles"], category, "pedestrian safety")
            if variant == 5:
                return self._finish(title, f"A {vehicle} is approaching a zebra crossing. What should the driver watch for?",
                    "Pedestrians", ["Only parked cars", "Only road markings", "Nothing"], category, "pedestrian awareness")
            if variant == 6:
                return self._finish(title, f"You see children near the road while travelling at {speed} km/h. What should you do?",
                    "Slow down and stay ready to stop", ["Accelerate", "Look away", "Drive closer"], category, "safe speed")
            if variant == 7:
                return self._finish(title, f"In {location}, a pedestrian steps toward the road while you drive at {speed} km/h. What is safest?",
                    "Slow down and give them space", ["Speed up", "Drive through quickly", "Ignore the crossing"], category, "pedestrian safety")
            if variant == 8:
                light = self._rng.choice(["red", "yellow"])
                answer = "Stop or prepare to stop safely" if light == "red" else "Prepare to stop safely"
                return self._finish(title, f"Your traffic light is {light}. What should you do?", answer,
                    ["Accelerate sharply", "Ignore the signal", "Overtake the vehicle ahead"], category, "traffic lights")
            sign = self._rng.choice(["school", "pedestrian", "speed-limit", "road-work"])
            return self._finish(title, f"You see a {sign} warning sign ahead. What is a safe response?",
                "Pay attention and adjust your driving", ["Ignore it", "Race past it", "Close your eyes"], category, "road signs")
        return self._generate_unique("highway", build)

    def _highway_medium(self, category, title):
        def build():
            speed = self._rng.randint(30, 70)
            distance = self._rng.choice([15, 20, 25, 30, 40])
            variant = self._rng.randrange(7)
            choices = [
                (f"You approach a zebra crossing at {speed} km/h and see someone waiting to cross. What is the safest action?",
                 "Slow down and yield", ["Sound the horn and continue", "Accelerate past", "Stop only after the crossing"]),
                (f"A traffic light changes from green to yellow while you approach at {speed} km/h. What should you generally do?",
                 "Prepare to stop safely", ["Accelerate sharply", "Ignore the light", "Overtake the car ahead"]),
                ("A vehicle ahead is turning across your lane. What should you do?",
                 "Reduce speed and keep a safe distance", ["Drive beside it", "Overtake immediately", "Follow very closely"]),
                ("You are near a school area and pedestrians are nearby. What is the safer driving approach?",
                 "Reduce speed and stay ready to stop", ["Accelerate", "Use the horn continuously", "Drive close to pedestrians"]),
                (f"A car is {distance} m ahead of you on a narrow road. What helps keep the situation safe?",
                 "Leave enough following distance", ["Drive bumper-to-bumper", "Overtake without checking", "Use the shoulder"]),
                (f"Rain begins while you are driving at {speed} km/h. What is a sensible response?",
                 "Reduce speed and increase your following gap", ["Accelerate", "Turn off the headlights", "Drive closer to the car ahead"]),
                (f"A pedestrian is close to the road while you travel at {speed} km/h. What should you be prepared for?",
                 "A sudden crossing or movement", ["Nothing can happen", "Pedestrians always stop", "You can ignore the roadside"]),
            ]
            q, a, wrong = choices[variant]
            return self._finish(title, q, a, wrong, category, "road safety application")
        return self._generate_unique("highway", build)

    def _highway_hard(self, category, title):
        def build():
            location = self._rng.choice(["Thimphu", "Paro", "Punakha", "Phuentsholing", "Wangdue", "Samdrup Jongkhar"])
            speed = self._rng.randint(35, 70)
            gap = self._rng.randint(2, 6)
            visibility = self._rng.choice([40, 60, 80, 100, 120])
            weather = self._rng.choice(["wet", "foggy", "clear but narrow", "busy", "steep and winding"])
            vehicle = self._rng.choice(["bus", "truck", "taxi", "pickup", "motorcycle"])
            scenarios = [
                (f"You are following a {vehicle} on a {weather} road near {location}. Why should you increase your normal following gap by about {gap} seconds?",
                 "There may be more stopping distance or less time to react", ["It always makes the engine stronger", "It guarantees a faster journey", "It removes the need for brakes"]),
                (f"You approach a blind bend near {location} at {speed} km/h with a {vehicle} ahead. What is safest?",
                 "Keep back and wait for a clear view before passing", ["Pass on the blind bend", "Use the shoulder to pass", "Accelerate around it"]),
                (f"A pedestrian steps onto a zebra crossing while you travel at {speed} km/h in {location}. What should you prioritize?",
                 "Keeping the pedestrian safe", ["Beating nearby traffic", "Passing closely", "Stopping only if traffic is heavy"]),
                (f"You begin overtaking but visibility is only about {visibility} m on a {weather} road. What should you do if you cannot confirm the road is clear?",
                 "Wait until the view is clear", ["Continue because you already started", "Use the shoulder", "Accelerate harder"]),
                (f"A {vehicle} ahead brakes suddenly while visibility is about {visibility} m. Which action gives the best safety margin?",
                 "Leave a larger following distance", ["Follow more closely", "Overtake immediately", "Look away from traffic"]),
                (f"At an intersection near {location} with limited visibility of {visibility} m, another vehicle may enter your path. What should you do?",
                 "Approach cautiously and be ready to stop", ["Accelerate through", "Assume it is empty", "Drive on the wrong side"]),
                (f"You are on a {weather} road at {speed} km/h and the vehicle ahead leaves little space. What is safest?",
                 "Ease off and restore a safe gap", ["Move closer", "Flash lights continuously", "Pass without checking"]),
                (f"Near {location}, a road sign warns of a sharp downhill section. What is the best approach?",
                 "Reduce speed early and stay in control", ["Accelerate downhill", "Coast blindly", "Overtake at the bend"]),
            ]
            q, a, wrong = self._rng.choice(scenarios)
            return self._finish(title, q, a, wrong, category, "advanced road safety")
        return self._generate_unique("highway", build)

    # ---------------- MARKETPLACE ----------------
    def _market_easy(self, category, title):
        def build():
            kind = self._rng.randrange(3)
            if kind == 0:
                qty = self._rng.randint(2, 10)
                price = self._rng.randint(10, 60)
                total = qty * price
                return self._finish(title,
                    f"A shopper buys {qty} items at Nu. {price} each. What is the total cost?",
                    total, [total-price, total+price, total+10], category, "shopping multiplication")
            if kind == 1:
                price = self._rng.randint(20, 100)
                paid = price + self._rng.randint(10, 70)
                return self._finish(title,
                    f"An item costs Nu. {price}. You pay Nu. {paid}. How much change should you receive?",
                    paid-price, [paid-price-5, paid-price+5, paid-price+10], category, "change")
            qty = self._rng.randint(2, 9)
            unit = self._rng.randint(5, 35)
            total = qty * unit
            return self._finish(title,
                f"{qty} identical vegetables cost Nu. {total} altogether. What is the price per item?",
                unit, [unit-2, unit+2, unit+5], category, "unit price")
        return self._generate_unique("marketplace", build)

    def _market_medium(self, category, title):
        def build():
            kind = self._rng.randrange(4)
            if kind == 0:
                price = self._rng.randint(80, 500)
                pct = self._rng.choice([10, 15, 20, 25, 30])
                sale = price - price*pct//100
                return self._finish(title,
                    f"A market stall lists a basket at Nu. {price} and gives a {pct}% discount. What is the sale price?",
                    sale, [sale-5, sale+5, sale+10], category, "discount")
            if kind == 1:
                cost = self._rng.randint(50, 300)
                pct = self._rng.choice([10, 15, 20, 25, 30])
                sale = cost + cost*pct//100
                return self._finish(title,
                    f"A seller buys produce for Nu. {cost} and wants a {pct}% profit. What selling price should be used?",
                    sale, [sale-10, sale+10, sale+20], category, "profit")
            if kind == 2:
                budget = self._rng.randint(400, 1400)
                seeds = self._rng.randint(80, budget//3)
                fert = self._rng.randint(60, budget//3)
                remain = budget-seeds-fert
                return self._finish(title,
                    f"A shopper has Nu. {budget}. They spend Nu. {seeds} on seeds and Nu. {fert} on fertilizer. How much remains?",
                    remain, [remain-20, remain+20, remain+40], category, "budgeting")
            qty = self._rng.randint(3, 8)
            p1 = self._rng.randint(20, 90)
            p2 = self._rng.randint(30, 110)
            total = qty*p1 + qty*p2
            return self._finish(title,
                f"A customer buys {qty} bags at Nu. {p1} each and {qty} packets at Nu. {p2} each. What is the total bill?",
                total, [total-p1, total+p2, total+20], category, "multi-item transaction")
        return self._generate_unique("marketplace", build)

    def _market_hard(self, category, title):
        def build():
            kind = self._rng.randrange(3)
            if kind == 0:
                price = self._rng.randint(400, 1800)
                p1 = self._rng.choice([10, 15, 20])
                p2 = self._rng.choice([5, 10, 15])
                final = price * (100-p1)//100
                final = final * (100-p2)//100
                return self._finish(title,
                    f"A machine costs Nu. {price}. A shop gives {p1}% off, then another {p2}% off the reduced price. What is the final price?",
                    final, [final-20, final+20, final+40], category, "successive discounts")
            if kind == 1:
                cost = self._rng.randint(250, 1200)
                markup = self._rng.choice([12, 15, 18, 20, 25])
                discount = self._rng.choice([5, 8, 10, 12])
                marked = cost*(100+markup)//100
                sale = marked*(100-discount)//100
                diff = sale-cost
                label = "profit" if diff >= 0 else "loss"
                return self._finish(title,
                    f"A seller buys goods for Nu. {cost}, marks them up by {markup}%, then discounts the marked price by {discount}%. What is the final {label}?",
                    abs(diff), [abs(diff)-10, abs(diff)+10, abs(diff)+20], category, "profit/loss")
            fixed = self._rng.randint(120, 500)
            unit_cost = self._rng.randint(8, 30)
            unit_sell = unit_cost + self._rng.randint(5, 25)
            minimum = (fixed + (unit_sell-unit_cost) - 1) // (unit_sell-unit_cost)
            return self._finish(title,
                f"A stall has Nu. {fixed} in fixed costs. Each item costs Nu. {unit_cost} and sells for Nu. {unit_sell}. What is the minimum number of items needed to cover the fixed cost?",
                minimum, [minimum-1, minimum+1, minimum+2], category, "break-even")
        return self._generate_unique("marketplace", build)

    def get_question(self, category=None, title="Quick Question!", fallback_categories=()):
        phase = _category_phase(category, fallback_categories)
        # Explicit phase wins when caller has supplied a generic category.
        if category in (None, "", "general", "daily", "daily_farm"):
            phase = self.phase
        category = category or "general"
        title = title or "Quick Question!"
        if phase == "highway":
            return {"Easy": self._highway_easy, "Medium": self._highway_medium, "Hard": self._highway_hard}[self.difficulty](category, title)
        if phase == "marketplace":
            return {"Easy": self._market_easy, "Medium": self._market_medium, "Hard": self._market_hard}[self.difficulty](category, title)
        return {"Easy": self._farm_easy, "Medium": self._farm_medium, "Hard": self._farm_hard}[self.difficulty](category, title)

    def get_daily_set(self, day=1, set_size=3, title="Daily Farmer Quiz!", fallback_categories=("general",)):
        old_phase = self.phase
        self.set_phase("farm")
        result = [
            self.get_question(
                category="daily_farm",
                title=title,
                fallback_categories=fallback_categories,
            )
            for _ in range(max(0, int(set_size)))
        ]
        self.set_phase(old_phase)
        return result

    def get_state(self):
        return {
            "difficulty": self.difficulty,
            "phase": self.phase,
            "recent_signatures": list(self._recent),
            "counter": self._counter,
        }

    def load_state(self, state):
        state = state or {}
        self.set_difficulty(state.get("difficulty", self.__class__.active_difficulty))
        self.set_phase(state.get("phase", self.__class__.active_phase))
        self.reset_history()
        for sig in list(state.get("recent_signatures", []))[-self.recent_limit:]:
            if isinstance(sig, str):
                self._recent.append(sig)
                self._recent_set.add(sig)
        self._counter = int(state.get("counter", 0) or 0)
