
import sys

import numpy as np
import matplotlib.pyplot as plt
import grpc
import gRPCClient.stubs.nidaqmx_pb2 as nidaqmx_types
import gRPCClient.stubs.nidaqmx_pb2_grpc as grpc_nidaqmx

SERVER_ADDRESS = "crio-9049"
SERVER_PORT = "31763"
PHYSICAL_CHANNEL = "Mod1/ai0"

def plot_read_response(read_response, sample_rate, num_channels):
    """
    Plot samples returned by NI-DAQmx gRPC ReadAnalogF64.

    Parameters
    ----------
    read_response : ReadAnalogF64Response
        gRPC response object containing read_array.
    sample_rate : float
        Sample rate in Hz.
    num_channels : int
        Number of channels acquired.
    """

    samples = np.asarray(read_response.read_array, dtype=float)

    # Reshape to (channels, samples_per_channel)
    samples_per_chan = read_response.samps_per_chan_read
    samples = samples.reshape(num_channels, samples_per_chan)

    time = np.arange(samples_per_chan) / sample_rate

    plt.figure()
    for ch in range(num_channels):
        plt.plot(time, samples[ch], label=f"Channel {ch}")

    plt.xlabel("Time (s)")
    plt.ylabel("Voltage (V)")
    plt.title("DAQ Analog Input Samples")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.show()

if len(sys.argv) >= 2:
    SERVER_ADDRESS = sys.argv[1]
if len(sys.argv) >= 3:
    SERVER_PORT = sys.argv[2]
if len(sys.argv) >= 4:
    PHYSICAL_CHANNEL = sys.argv[3]

# Create a gRPC channel + client.
channel = grpc.insecure_channel(f"{SERVER_ADDRESS}:{SERVER_PORT}")
client = grpc_nidaqmx.NiDAQmxStub(channel)
task = None


def check_for_warning(response):
    """Print to console if the status indicates a warning."""
    if response.status > 0:
        warning_message = client.GetErrorString(
            nidaqmx_types.GetErrorStringRequest(error_code=response.status)
        )
        sys.stderr.write(f"{warning_message.error_string}\nWarning status: {response.status}\n")


try:
    create_task_response = client.CreateTask(
        nidaqmx_types.CreateTaskRequest(session_name="my task")
    )
    task = create_task_response.task

    client.CreateAIVoltageChan(
        nidaqmx_types.CreateAIVoltageChanRequest(
            task=task,
            physical_channel=PHYSICAL_CHANNEL,
            terminal_config=nidaqmx_types.INPUT_TERM_CFG_WITH_DEFAULT_CFG_DEFAULT,
            min_val=0.0,
            max_val=5.0,
            units=nidaqmx_types.VOLTAGE_UNITS2_VOLTS,
        )
    )

    client.CfgSampClkTiming(
        nidaqmx_types.CfgSampClkTimingRequest(
            task=task,
            rate=1000.0,
            active_edge=nidaqmx_types.EDGE1_RISING,
            sample_mode=nidaqmx_types.ACQUISITION_TYPE_FINITE_SAMPS,
            samps_per_chan=1000,
        )
    )

    start_task_response = client.StartTask(nidaqmx_types.StartTaskRequest(task=task))
    check_for_warning(start_task_response)

    # Get the number of channels. This may be greater than 1 if the physical_channel
    # parameter is a list or range of channels.
    get_num_chans_response = client.GetTaskAttributeUInt32(
        nidaqmx_types.GetTaskAttributeUInt32Request(
            task=task, attribute=nidaqmx_types.TASK_ATTRIBUTE_NUM_CHANS
        )
    )
    number_of_channels = get_num_chans_response.value

    read_response = client.ReadAnalogF64(
        nidaqmx_types.ReadAnalogF64Request(
            task=task,
            num_samps_per_chan=1000,
            array_size_in_samps=number_of_channels * 1000,
            fill_mode=nidaqmx_types.GROUP_BY_GROUP_BY_CHANNEL,
            timeout=10.0,
        )
    )

    stop_task_response = client.StopTask(nidaqmx_types.StopTaskRequest(task=task))
    check_for_warning(stop_task_response)
    print(
        f"Acquired {len(read_response.read_array)} samples",
        f"({read_response.samps_per_chan_read} samples per channel)",
    )

    plot_read_response(read_response, 1000, 1)

except grpc.RpcError as rpc_error:
    error_message = str(rpc_error.details() or "")
    for entry in rpc_error.trailing_metadata() or []:
        if entry.key == "ni-error":
            value = entry.value if isinstance(entry.value, str) else entry.value.decode("utf-8")
            error_message += f"\nError status: {value}"
    if rpc_error.code() == grpc.StatusCode.UNAVAILABLE:
        error_message = f"Failed to connect to server on {SERVER_ADDRESS}:{SERVER_PORT}"
    elif rpc_error.code() == grpc.StatusCode.UNIMPLEMENTED:
        error_message = (
            "The operation is not implemented or is not supported/enabled in this service"
        )
    print(f"{error_message}")
finally:
    if task:
        client.ClearTask(nidaqmx_types.ClearTaskRequest(task=task))




