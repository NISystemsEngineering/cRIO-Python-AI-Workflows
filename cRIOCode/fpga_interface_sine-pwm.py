"""This script acts as a host-side control interface for an NI FPGA target.
It allows a user to interactively modify signal parameters in real-time
through a command-line interface.

Session Initialization: The script connects to the NI RIO device and
loads the specified .lvbitx bitfile onto the FPGA.

Register Mapping: It maps specific FPGA hardware registers (scale, 
dutycycle, stop, and sine-pwm) to Python variables for direct interaction.

Command Loop Entry: The script enters a continuous "While" loop, pausing
to wait for manual user input via the terminal.

Input Parsing & Validation:
    sine OR pwm  → switch to sine or pwm output
    scale X      → sets scale (0.0 to 5.0)
    duty X       → sets dutycycle (0.0 to 1.0)
    stop         → stop FPGA loop

FPGA Register Update: Upon valid input, the script performs a hardware 
write operation, immediately updating the behavior of the FPGA logic.

Termination: When the stop command is received, the script writes a high signal
to the FPGA's stop register to halt internal logic and closes the hardware session.
"""

import os
from nifpga import Session

bitfilePath = os.path.join(os.path.dirname(__file__), "sine-pwm.lvbitx")
fpgaTarget = "RIO0"

with Session(bitfilePath, fpgaTarget) as session:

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
