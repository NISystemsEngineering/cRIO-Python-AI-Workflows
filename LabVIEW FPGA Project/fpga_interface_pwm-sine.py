import os
from nifpga import Session

bitfilePath = os.path.join(os.path.dirname(__file__), "..", "cRIOCode", "sine-pwm.lvbitx")

with Session(bitfilePath, "RIO0") as session:

    scale = session.registers['scale']
    dutycycle = session.registers['dutycycle']
    stop = session.registers['stop']
    sinepwm = session.registers['sine-pwm']

    print("Commands:")
    print("  sine OR pwm  → switch to sine or pwm output")
    print("  scale X      → sets scale (0.0 to 5.0)")
    print("  duty X       → sets dutycycle (0.0 to 1.0)")
    print("  stop         → stop FPGA loop")
    print()

    while True:
        user_input = input("Enter command: ").strip()

        # Stop FPGA
        if user_input.lower() == "stop":
            print("Stopping FPGA Loop")
            stop.write(1)
            break

        if user_input.lower() == "sine":
            print(f"Switching to sine output")
            sinepwm.write(True)
            continue

        if user_input.lower() == "pwm":
            print(f"Switching to pwm output")
            sinepwm.write(False)
            continue

        # Split into command + argument
        parts = user_input.split()

        if len(parts) != 2:
            print("Invalid format. Use: scale X   or   duty X")
            continue

        command, value_str = parts[0].lower(), parts[1]

        # Validate value
        try:
            value = float(value_str)
        except ValueError:
            print("Invalid number. Example: scale 2.5")
            continue

        # Handle commands
        if command == "scale":
            if 0.0 <= value <= 5.0:
                print(f"Writing {value} → scale")
                scale.write(value)
            else:
                print("Scale must be between 0.0 and 5.0")

        elif command == "duty":
            if 0.0 <= value <= 1.0:
                print(f"Writing {value} → dutycycle")
                dutycycle.write(value)
            else:
                print("Dutycycle must be between 0.0 and 1.0")

        else:
            print("Unknown command. Use: scale or duty")
