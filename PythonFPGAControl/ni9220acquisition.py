"""
This example demonstrates a workflow for developing DAQmx code for interfacing with 
C-Series devices in a cRIO using simulated devices on a development machine.

This code can be run locally with a simulated cDAQ chassis and C-Series modules and then
copied to a cRIO and run against real hardware.

This script expects an analog input module 'Mod1' in a simulated cDAQ chassis and
in an actual cRIO.

It also requires that the nidaqmx python api is installed on the dev machine and cRIO.

"""
import threading
import queue
import sys
import time

import nidaqmx
from nidaqmx.constants import AcquisitionType, TerminalConfiguration
from nidaqmx.stream_readers import AnalogSingleChannelReader
import numpy as np


def keyboard_listener(cmd_q: queue.Queue):
    """
    Simple blocking stdin listener. Type 'q' (and press Enter) to stop.
    Runs in a background thread and posts commands to the queue.
    """
    try:
        while True:
            user_in = input().strip().lower()
            if user_in == 'q':
                cmd_q.put('quit')
                break
    except EOFError:
        # In case input stream is closed (e.g., in some IDE consoles)
        cmd_q.put('quit')


def main():
    # ---- User-configurable parameters ----
    physical_channel = "NIcDAQ-9177/Mod1/ai0"  # CH0 of NI 9220 (adjust to your system)
    sample_rate = 10000                  # samples per second
    samples_per_read = 1000              # block size per read (100 ms of data at 10 kS/s)
    input_range = (-10.0, 10.0)          # NI 9220 is typically ±10 V
    term_cfg = TerminalConfiguration.DEFAULT  # Change to RSE/NRSE/DIFF as needed
    # -------------------------------------

    print(f"Opening DAQmx task on {physical_channel}...")
    cmd_q = queue.Queue()

    # Start keyboard listener in background thread
    kb_thread = threading.Thread(target=keyboard_listener, args=(cmd_q,), daemon=True)
    kb_thread.start()

    with nidaqmx.Task() as task:
        # Create analog input voltage channel
        task.ai_channels.add_ai_voltage_chan(
            physical_channel,
            terminal_config=term_cfg,
            min_val=input_range[0],
            max_val=input_range[1]
        )

        # Configure continuous timing
        task.timing.cfg_samp_clk_timing(
            rate=sample_rate,
            sample_mode=AcquisitionType.CONTINUOUS,
            samps_per_chan=samples_per_read  # buffer suggestion
        )

        # Use a stream reader for efficient reads
        reader = AnalogSingleChannelReader(task.in_stream)

        # Allocate numpy buffer for reads
        data = np.zeros(samples_per_read, dtype=np.float64)

        # Start the task
        task.start()
        print(f"Started. Reading continuously at {sample_rate} S/s from {physical_channel}.")
        print('Type "q" and press Enter to quit.\n')

        # Main acquisition loop
        total_samples = 0
        t0 = time.time()
        try:
            while True:
                # Non-blocking check for quit command
                try:
                    if cmd_q.get_nowait() == 'quit':
                        print("\nQuit command received.")
                        break
                except queue.Empty:
                    pass

                # Read a block of samples (blocking until samples_per_read ready)
                reader.read_many_sample(
                    data,
                    number_of_samples_per_channel=samples_per_read,
                    timeout=10.0  # seconds
                )

                total_samples += samples_per_read

                # Example: compute simple stats and print once per block
                v_min = float(np.min(data))
                v_max = float(np.max(data))
                v_avg = float(np.mean(data))

                # Print a short status line; keep it lightweight
                elapsed = time.time() - t0
                rate = total_samples / elapsed if elapsed > 0 else 0.0
                print(
                    f"Block: {samples_per_read} samples | "
                    f"Min: {v_min:+.4f} V  Max: {v_max:+.4f} V  Avg: {v_avg:+.4f} V | "
                    f"Effective rate: {rate:,.0f} S/s",
                    end="\r",
                    flush=True
                )
        except KeyboardInterrupt:
            print("\nInterrupted by user (Ctrl+C).")
        except nidaqmx.DaqError as e:
            print(f"\nDAQmx Error: {e}")
        finally:
            # Task will stop/close by exiting context manager, but we can stop explicitly
            try:
                task.stop()
            except Exception:
                pass

    print("\nAcquisition stopped. Goodbye!")


if __name__ == "__main__":
    # On Windows console, make sure ANSI/flush behavior is sane
    try:
        main()
    except Exception as ex:
        print(f"Fatal error: {ex}", file=sys.stderr)
        sys.exit(1)