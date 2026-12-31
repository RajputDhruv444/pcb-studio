"""Finite offline design grammar. All graphs must compile with KiCad."""

import re
from uuid import uuid4
from design import library
from sheet import compile_sheet


def propose(q, run, *, graph=None):
    text = q["description"].strip().lower()
    parts = []

    def part(ref, key, fp, value, x, y, *nets):
        parts.append(
            dict(
                ref=ref,
                key=key,
                fp=library.get(fp, fp).replace("/", ":"),
                value=value,
                x=x,
                y=y,
                angle=0,
                mirror=False,
                nets={str(i + 1): n for i, n in enumerate(nets)},
            )
        )

    def supply(net, value):
        part(
            "J1", "Connector_Generic:Conn_01x02", "Header", value, 155, 250, net, "GND"
        )

    match = re.fullmatch(
        r"(?:design (?:an? )?)?(3\.3|5|9|12)\s*v (?:red )?led(?: indicator)?(?: (?:at )?(\d+)\s*ma)?",
        text,
    )
    from design_search import propose_passive

    custom = propose_passive(text, part, supply)
    if graph is not None:
        from logic_tools import physical_logic

        supply("VCC", "3.3V")
        parts[0]["externalSupply"] = True
        parts[0].update(x=120, y=100)
        note = physical_logic(graph, part)
    elif text in ("uno ultrasonic alarm", "uno motor driver"):
        supply("VCC", "5V")
        parts[0]["externalSupply"] = True
        connector = "Connector_Generic:Conn_01x"
        if text.endswith("alarm"):
            part(
                "J2",
                connector + "04",
                "Header4",
                "UNO",
                350,
                230,
                "TRIG",
                "ECHO",
                "ALARM",
                "GND",
            )
            part(
                "J3",
                connector + "04",
                "Header4",
                "HC-SR04",
                820,
                230,
                "VCC",
                "TRIG",
                "ECHO",
                "GND",
            )
            part("R1", "Device:R", "Resistor", "1k", 450, 490, "ALARM", "RED")
            part("D1", "Device:LED", "LED", "Red", 750, 490, "GND", "RED")
            part("C1", "Device:C", "Capacitor", "100nF", 150, 490, "VCC", "GND")
            note = (
                "Uno 5 V logic only. J1 regulated 5 V. J2 D3, D4, D13, GND. "
                "J3 HC-SR04 VCC, TRIG, ECHO, GND. Do not feed 5 V ECHO to 3.3 V GPIO. "
                "Firmware Lab example 5 signals below 30 cm. No safety or security certification."
            )
        else:
            part(
                "U1",
                "Driver_Motor:L293",
                "Package_DIP:DIP-16_W7.62mm",
                "L293D",
                530,
                330,
                "ENA",
                "IN1",
                "MA1",
                "GND",
                "GND",
                "MA2",
                "IN2",
                "VCC",
                "ENB",
                "IN3",
                "MB1",
                "GND",
                "GND",
                "MB2",
                "IN4",
                "VCC",
            )
            for i, (en, a, b) in enumerate(
                [("ENA", "IN1", "IN2"), ("ENB", "IN3", "IN4")]
            ):
                part(
                    f"J{i + 2}",
                    connector + "04",
                    "Header4",
                    "Control",
                    165,
                    420 + 200 * i,
                    en,
                    a,
                    b,
                    "GND",
                )
                part(
                    f"J{i + 4}",
                    connector + "02",
                    "Header",
                    "Motor",
                    880,
                    220 + 200 * i,
                    f"M{'AB'[i]}1",
                    f"M{'AB'[i]}2",
                )
                part(
                    f"R{i + 1}",
                    "Device:R",
                    "Resistor",
                    "10k",
                    345,
                    430 + 190 * i,
                    en,
                    "GND",
                )
                part(
                    f"C{i + 1}",
                    "Device:C",
                    "Capacitor",
                    "100nF",
                    570 + 190 * i,
                    620,
                    "VCC",
                    "GND",
                )
            note = (
                "External regulated 5 V to J1 for both L293D rails. J2 D5, D6, D7, GND. "
                "J4 motor A. Firmware Lab example 6 uses A0 speed and D2 reverse. "
                "J3 second enable, IN3, IN4, GND controls J5 separately. Drive all inputs. "
                "Verify stall current, voltage drop, heat, bulk bypass and trace widths before use. "
                "Do not power motors from Uno USB."
            )
    elif custom:
        note = custom
    elif match:
        voltage = float(match[1])
        ma = int(match[2] or 5)
        if not 1 <= ma <= 10:
            raise ValueError("Choose 1–10 mA")
        resistance = next(
            r
            for r in [
                i * j
                for j in (10, 100, 1000)
                for i in (10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82)
            ]
            if r >= (voltage - 2) * 1000 / ma
        )
        supply("VCC", f"{voltage:g}V")
        part("R1", "Device:R", "Resistor", f"{resistance}R", 475, 180, "VCC", "ANODE")
        part("D1", "Device:LED", "LED", "Red", 790, 320, "GND", "ANODE")
        note = f"Red LED assumed 2 V forward drop. Next E12 value {resistance} Ω gives {(voltage - 2) * 1000 / resistance:.2f} mA and {(voltage - 2) ** 2 / resistance * 1000:.1f} mW. Verify polarity, limits and resistor rating."
    elif text in ("5v divider", "5v rc filter"):
        supply("VIN", "5V")
        part("R1", "Device:R", "Resistor", "10k", 415, 145, "VIN", "OUT")
        if text.endswith("divider"):
            part("R2", "Device:R", "Resistor", "10k", 615, 365, "OUT", "GND")
            note = "Unloaded 2.5 V output with two equal resistors. Account for load impedance."
        else:
            part("C1", "Device:C", "Capacitor", "100nF", 615, 365, "OUT", "GND")
            note = "Low-pass, 10 kΩ and 100 nF. Ideal unloaded cutoff 159 Hz. Choose a capacitor rated above 5 V."
        part(
            "J2",
            "Connector_Generic:Conn_01x02",
            "Header",
            "Output",
            870,
            245,
            "OUT",
            "GND",
        )
    elif text in ("and gate", "or gate", "nand gate", "nor gate", "xor gate"):
        from logic_tools import GATES

        code = next(n for gate, n in GATES.values() if text == gate + " gate")
        supply("VCC", "3.3V")
        parts[0]["externalSupply"] = True
        part(
            "U1",
            f"74xGxx:74LVC1G{code}",
            "Package_TO_SOT_SMD:SOT-23-5",
            f"SN74LVC1G{code}DBVR",
            525,
            265,
            "A",
            "B",
            "GND",
            "Y",
            "VCC",
        )
        part("C1", "Device:C", "Capacitor", "100nF", 355, 490, "VCC", "GND")
        part(
            "J2",
            "Connector_Generic:Conn_01x03",
            "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
            "Logic",
            880,
            260,
            "A",
            "B",
            "Y",
        )
        note = f"SN74LVC1G{code}DBVR · SOT-23-5. J1 supplies regulated 3.3 V and common ground (power flags). J2 A, B, Y. Drive both inputs. Place C1 beside supply pins before routing."
    else:
        raise ValueError(
            "Use a listed pattern. No other circuit or constraints inferred."
        )
    sheet = dict(
        version=1,
        id=str(uuid4()),
        parts=parts,
        w=85 if graph or text.startswith("uno") else 60,
        h=60 if graph or text.startswith("uno") else 45,
    )
    _, checked, _, issues = compile_sheet(sheet, run)
    for part, _, description, _, _ in checked:
        part["pins"] = description["pins"]
    if any(i["severity"] == "error" for i in issues):
        raise ValueError(str(issues)[:450])
    return dict(sheet=sheet, note=note, issues=issues)
