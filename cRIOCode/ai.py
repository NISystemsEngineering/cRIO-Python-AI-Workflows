
"""Analog input voltage acquisition.

This example demonstrates how to acquire a continuous amount of data
using the Python DAQmx API running directly on a cRIO.

First an hardware timed analog input task is created running at 1000
samples per second.

Then the code enters a loop where data is read in and displayed using
termchart, a simple terminal plotting utility.

This loop runs indefinitely until the loop is interrupted using Ctrl+c.

Finally, the DAQmx task is stopped.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import nidaqmx
import termchart
from nidaqmx.constants import AcquisitionType

graph = termchart.Graph([])

with nidaqmx.Task() as task:
    task.ai_channels.add_ai_voltage_chan("Mod1/ai0")
    task.timing.cfg_samp_clk_timing(1000.0, sample_mode=AcquisitionType.CONTINUOUS)
    task.start()
    print("Running task. Press Ctrl+C to stop.")

    try:
        total_read = 0
        while True:
            data = task.read(number_of_samples_per_channel=1000)
            read = len(data)
            total_read += read
            os.system('cls' if os.name == 'nt' else 'clear')
            graph.data = data[:200]
            graph.draw()
            print(f"Acquired data: {read} samples. Total {total_read}.", end="\r")
    except KeyboardInterrupt:
        pass
    finally:
        task.stop()
        print(f"\nAcquired {total_read} total samples.")
