from os import wait
from nifpga import Session

with Session("/home/admin/PythonFPGAControl/criosineshift_FPGATarget_NI9381AdvancedIO.lvbitx", "RIO0") as session:
    offset = session.registers['Offset']
    stop = session.registers['stop']
    ai_fifo_full = session.registers['AI FIFO Full']
    while True:
        user_input = input("Enter a number 0 through 4 or 'stop': ")

        if user_input.lower() == "stop":
            print("Stopping FPGA Loop")
            stop.write(1)
            break

        # Validate numeric input
        if user_input.isdigit() and 0 <= int(user_input) <= 4:
            print("Setting sine wave output offset to " + user_input)
            offset.write(user_input)
        else:
            print("Invalid input")
    #data = my_indicator.read()
    #print(data)  # prints 16