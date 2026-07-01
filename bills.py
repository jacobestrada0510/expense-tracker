import json
from datetime import datetime, timedelta, date
import calendar
from colorama import Fore, Style, init

init(autoreset=True)

DAYS_OF_WEEK = {
    "Monday": 0, "Tuesday": 1, "Wednesday": 2,
    "Thursday": 3, "Friday": 4, "Saturday": 5, "Sunday": 6
}

def load_data():
    with open("bills.json", "r") as file:
        return json.load(file)

def save_data(data):
    with open("bills.json", "w") as file:
        json.dump(data, file, indent=4)

def next_due_date(due_day):
    today = datetime.today().date()
    month = today.month
    year = today.year
    last_day = calendar.monthrange(year, month)[1]
    day = min(due_day, last_day)
    due_date = today.replace(day=day)
    if due_date < today:
        if month == 12:
            month = 1
            year += 1
        else:
            month += 1
        last_day = calendar.monthrange(year, month)[1]
        day = min(due_day, last_day)
        due_date = today.replace(year=year, month=month, day=day)
    return due_date

def most_recent_payday(paycheck, due_date):
    frequency = paycheck["frequency"]
    if frequency == "weekly":
        target = DAYS_OF_WEEK[paycheck["day"]]
        days_behind = (due_date.weekday() - target) % 7
        return due_date - timedelta(days=days_behind)
    elif frequency == "biweekly":
        target = DAYS_OF_WEEK[paycheck["day"]]
        reference = datetime.strptime(paycheck["reference_date"], "%Y-%m-%d").date()
        days_behind = (due_date.weekday() - target) % 7
        candidate = due_date - timedelta(days=days_behind)
        diff = (candidate - reference).days
        if diff % 14 == 0:
            return candidate
        else:
            return candidate - timedelta(days=7)
    elif frequency == "twice a month":
        day1 = paycheck["day1"]
        day2 = paycheck["day2"]
        year = due_date.year
        month = due_date.month
        def get_date(y, m, d):
            last = calendar.monthrange(y, m)[1]
            return date(y, m, min(d, last))
        prev_month = month - 1 if month > 1 else 12
        prev_year = year if month > 1 else year - 1
        candidates = [
            get_date(year, month, day1),
            get_date(year, month, day2),
            get_date(prev_year, prev_month, day1),
            get_date(prev_year, prev_month, day2)
        ]
        valid = [c for c in candidates if c <= due_date]
        return max(valid) if valid else None
    elif frequency == "monthly":
        day = paycheck["day"]
        year = due_date.year
        month = due_date.month
        last_day = calendar.monthrange(year, month)[1]
        candidate = due_date.replace(day=min(day, last_day))
        if candidate <= due_date:
            return candidate
        if month == 1:
            month = 12
            year -= 1
        else:
            month -= 1
        last_day = calendar.monthrange(year, month)[1]
        return date(year, month, min(day, last_day))

def get_covering_paycheck(due_date, paychecks):
    best_name = None
    best_date = None
    for paycheck in paychecks:
        payday = most_recent_payday(paycheck, due_date)
        if payday is not None:
            if best_date is None or payday > best_date:
                best_date = payday
                best_name = paycheck["name"]
    return best_name, best_date

PAYCHECK_COLORS = {}

def assign_paycheck_colors(paychecks):
    colors = [Fore.BLUE, Fore.MAGENTA, Fore.CYAN, Fore.YELLOW, Fore.GREEN]
    for i, paycheck in enumerate(paychecks):
        PAYCHECK_COLORS[paycheck["name"]] = colors[i % len(colors)]

def view_bills():
    data = load_data()
    bills = data["bills"]
    paychecks = data["paychecks"]
    if not bills:
        print(Fore.RED + "  No bills found.")
        return
    if not paychecks:
        print(Fore.RED + "  No paychecks set up. Use option 5 to add one.")
        return
    assign_paycheck_colors(paychecks)
    totals = {p["name"]: 0 for p in paychecks}
    print()
    print(Fore.CYAN + "--- BILLS BY PAYCHECK ---")
    for bill in bills:
        due_date = next_due_date(bill["due_day"])
        paycheck_name, paycheck_date = get_covering_paycheck(due_date, paychecks)
        color = PAYCHECK_COLORS.get(paycheck_name, Fore.WHITE)
        print(f"  {bill['name']}: ${bill['amount']:.2f} due on the {bill['due_day']} → {color}{paycheck_name}'s paycheck on {paycheck_date}")
        totals[paycheck_name] += bill["amount"]
    print()
    print(Fore.CYAN + "--- SUMMARY ---")
    total_income = sum(p["amount"] for p in paychecks)
    total_bills = sum(totals.values())
    for paycheck in paychecks:
        name = paycheck["name"]
        amount = paycheck["amount"]
        bills_total = totals[name]
        leftover = amount - bills_total
        leftover_color = Fore.GREEN if leftover >= 0 else Fore.RED
        color = PAYCHECK_COLORS.get(name, Fore.WHITE)
        print(f"  {color}{name}'s paycheck: ${amount:.2f} - ${bills_total:.2f} in bills = {leftover_color}${leftover:.2f} left over")
    total_leftover = total_income - total_bills
    leftover_color = Fore.GREEN if total_leftover >= 0 else Fore.RED
    print(f"  Total bills:     ${total_bills:.2f}")
    print(f"  Total leftover:  {leftover_color}${total_leftover:.2f}")
    print()

def add_bill():
    print()
    name = input("  Bill name: ")
    amount = float(input("  Amount: $"))
    due_day = int(input("  Day of month bill is due (1-31): "))
    data = load_data()
    data["bills"].append({"name": name, "amount": amount, "due_day": due_day})
    save_data(data)
    print(Fore.GREEN + f"  {name} added successfully.")
    print()

def edit_bill_amount():
    data = load_data()
    bills = data["bills"]
    if not bills:
        print(Fore.RED + "  No bills to edit.")
        return
    print()
    print(Fore.CYAN + "--- SELECT A BILL TO EDIT ---")
    for i, bill in enumerate(bills):
        print(f"  {i + 1}. {bill['name']} - ${bill['amount']:.2f} due on the {bill['due_day']}")
    print()
    choice = int(input("  Enter the number of the bill to edit: "))
    if 1 <= choice <= len(bills):
        selected = bills[choice - 1]
        print(f"  Current amount for {selected['name']}: ${selected['amount']:.2f}")
        new_amount = float(input("  Enter new amount: $"))
        data["bills"][choice - 1]["amount"] = new_amount
        save_data(data)
        print(Fore.GREEN + f"  {selected['name']} updated to ${new_amount:.2f} successfully.")
    else:
        print(Fore.RED + "  Invalid selection.")
    print()

def delete_bill():
    data = load_data()
    bills = data["bills"]
    if not bills:
        print(Fore.RED + "  No bills to delete.")
        return
    print()
    print(Fore.CYAN + "--- SELECT A BILL TO DELETE ---")
    for i, bill in enumerate(bills):
        print(f"  {i + 1}. {bill['name']} - ${bill['amount']:.2f} due on the {bill['due_day']}")
    print()
    choice = int(input("  Enter the number of the bill to delete: "))
    if 1 <= choice <= len(bills):
        removed = data["bills"].pop(choice - 1)
        save_data(data)
        print(Fore.GREEN + f"  {removed['name']} deleted successfully.")
    else:
        print(Fore.RED + "  Invalid selection.")
    print()

def view_paychecks(data):
    paychecks = data["paychecks"]
    if not paychecks:
        print(Fore.RED + "  No paychecks found.")
        return
    print()
    print(Fore.CYAN + "--- CURRENT PAYCHECKS ---")
    for i, p in enumerate(paychecks):
        if p["frequency"] in ["weekly", "biweekly"]:
            print(f"  {i + 1}. {p['name']} - ${p['amount']:.2f} - {p['frequency']} on {p['day']}s")
        elif p["frequency"] == "twice a month":
            print(f"  {i + 1}. {p['name']} - ${p['amount']:.2f} - twice a month on the {p['day1']} and {p['day2']}")
        elif p["frequency"] == "monthly":
            print(f"  {i + 1}. {p['name']} - ${p['amount']:.2f} - monthly on the {p['day']}")
    print()

def add_paycheck():
    print()
    name = input("  Paycheck name (e.g. Jacob, Wife): ").strip()
    amount = float(input("  Paycheck amount: $"))
    print("  Frequency options: weekly, biweekly, twice a month, monthly")
    frequency = input("  Frequency: ").strip().lower()
    paycheck = {"name": name, "amount": amount, "frequency": frequency}
    if frequency in ["weekly", "biweekly"]:
        print("  Days: Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday")
        day = input("  What day of the week do you get paid? ").strip().capitalize()
        paycheck["day"] = day
        if frequency == "biweekly":
            ref = input("  Enter your most recent payday (YYYY-MM-DD): ").strip()
            paycheck["reference_date"] = ref
    elif frequency == "twice a month":
        day1 = int(input("  First payday of the month (day number 1-31): "))
        day2 = int(input("  Second payday of the month (day number 1-31): "))
        paycheck["day1"] = day1
        paycheck["day2"] = day2
    elif frequency == "monthly":
        day = int(input("  What day of the month do you get paid? "))
        paycheck["day"] = day
    else:
        print(Fore.RED + "  Invalid frequency entered.")
        return
    data = load_data()
    data["paychecks"].append(paycheck)
    save_data(data)
    print(Fore.GREEN + f"  {name}'s paycheck added successfully.")
    print()

def edit_paycheck():
    data = load_data()
    if not data["paychecks"]:
        print(Fore.RED + "  No paychecks to edit.")
        return
    view_paychecks(data)
    choice = int(input("  Enter the number of the paycheck to edit: "))
    if 1 <= choice <= len(data["paychecks"]):
        selected = data["paychecks"][choice - 1]
        print(f"  Re-entering details for {selected['name']}'s paycheck.")
        print(f"  Press Enter to keep the current value shown in brackets.")
        print()
        name = input(f"  Paycheck name [{selected['name']}]: ").strip() or selected["name"]
        amount_input = input(f"  Amount [${selected['amount']:.2f}]: $").strip()
        amount = float(amount_input) if amount_input else selected["amount"]
        print("  Frequency options: weekly, biweekly, twice a month, monthly")
        frequency_input = input(f"  Frequency [{selected['frequency']}]: ").strip().lower()
        frequency = frequency_input if frequency_input else selected["frequency"]
        paycheck = {"name": name, "amount": amount, "frequency": frequency}
        if frequency in ["weekly", "biweekly"]:
            current_day = selected.get("day", "")
            print("  Days: Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday")
            day_input = input(f"  Day of week [{current_day}]: ").strip().capitalize()
            paycheck["day"] = day_input if day_input else current_day
            if frequency == "biweekly":
                current_ref = selected.get("reference_date", "")
                ref_input = input(f"  Most recent payday (YYYY-MM-DD) [{current_ref}]: ").strip()
                paycheck["reference_date"] = ref_input if ref_input else current_ref
        elif frequency == "twice a month":
            current_day1 = selected.get("day1", "")
            current_day2 = selected.get("day2", "")
            day1_input = input(f"  First payday [{current_day1}]: ").strip()
            day2_input = input(f"  Second payday [{current_day2}]: ").strip()
            paycheck["day1"] = int(day1_input) if day1_input else current_day1
            paycheck["day2"] = int(day2_input) if day2_input else current_day2
        elif frequency == "monthly":
            current_day = selected.get("day", "")
            while True:
                day_input = input(f"  Day of month [{current_day}]: ").strip()
                if not day_input:
                    if str(current_day).isdigit():
                        paycheck["day"] = int(current_day)
                        break
                    else:
                        print(Fore.RED + "  No valid current day found. Please enter a day number (1-31).")
                elif day_input.isdigit() and 1 <= int(day_input) <= 31:
                    paycheck["day"] = int(day_input)
                    break
                else:
                    print(Fore.RED + "  Invalid input. Please enter a number between 1 and 31.")
        data["paychecks"][choice - 1] = paycheck
        save_data(data)
        print(Fore.GREEN + f"  {name}'s paycheck updated successfully.")
    else:
        print(Fore.RED + "  Invalid selection.")
    print()

def delete_paycheck():
    data = load_data()
    if not data["paychecks"]:
        print(Fore.RED + "  No paychecks to delete.")
        return
    view_paychecks(data)
    choice = int(input("  Enter the number of the paycheck to delete: "))
    if 1 <= choice <= len(data["paychecks"]):
        removed = data["paychecks"].pop(choice - 1)
        save_data(data)
        print(Fore.GREEN + f"  {removed['name']}'s paycheck deleted successfully.")
    else:
        print(Fore.RED + "  Invalid selection.")
    print()

def manage_paychecks():
    while True:
        print()
        print(Fore.YELLOW + "--- MANAGE PAYCHECKS ---")
        print(Fore.YELLOW + "  1. View paychecks")
        print(Fore.YELLOW + "  2. Add a paycheck")
        print(Fore.YELLOW + "  3. Edit a paycheck")
        print(Fore.YELLOW + "  4. Delete a paycheck")
        print(Fore.YELLOW + "  5. Back to main menu")
        print()
        choice = input("  Choose an option: ").strip()
        if choice == "1":
            data = load_data()
            view_paychecks(data)
        elif choice == "2":
            add_paycheck()
        elif choice == "3":
            edit_paycheck()
        elif choice == "4":
            delete_paycheck()
        elif choice == "5":
            break
        else:
            print(Fore.RED + "  Invalid option, please choose 1-5.")

while True:
    print(Fore.YELLOW + "--- EXPENSE TRACKER ---")
    print(Fore.YELLOW + "  1. View bills and summary")
    print(Fore.YELLOW + "  2. Add a bill")
    print(Fore.YELLOW + "  3. Edit bill amount")
    print(Fore.YELLOW + "  4. Delete a bill")
    print(Fore.YELLOW + "  5. Manage paychecks")
    print(Fore.YELLOW + "  6. Exit")
    print()
    choice = input("Choose an option: ").strip()
    if choice == "1":
        view_bills()
    elif choice == "2":
        add_bill()
    elif choice == "3":
        edit_bill_amount()
    elif choice == "4":
        delete_bill()
    elif choice == "5":
        manage_paychecks()
    elif choice == "6":
        print(Fore.GREEN + "  Goodbye!")
        break
    else:
        print(Fore.RED + "  Invalid option, please choose 1-6.")
        print()