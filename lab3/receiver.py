import numpy as np
import pyaudio
import time
from datetime import datetime
current_timestamp = datetime.now()
# Constants for audio transmission/reception (same as sender)
SAMPLE_RATE = 44100
# CHUNK_SIZE = 1024
AMPLITUDE = 0.5
CONS = 0.8
BIT_DURATION = 0.5*CONS
CHUNK_SIZE = int(SAMPLE_RATE*BIT_DURATION)
SIFS_DURATION = 4.0*CONS  # Short Interframe Space
FREQ_1 = 1000 # Frequency used by user 1
FREQ_2 = 2500  # Frequency used by user 2
FREQ_3 = 3600 # Frequency used by user 3
FREQ_TOLERANCE = 50  # Allowed frequency error

def generate_sine_wave(frequency, duration, sampling_rate):
    t = np.linspace(0, duration, int(sampling_rate * duration), False)
    wave1 = np.sin(2 * np.pi * frequency * t)
    wave2 = np.zeros_like(wave1)
    wave = np.concatenate((wave1,wave2))
    return wave

def encode_bits(bits, frequency_0, frequency_1,frequency_null, bit_duration, sampling_rate):
    signal = np.array([])
    for bit in bits:
        if bit == '0':
            # print(frequency_0)
            wave = generate_sine_wave(frequency_0, bit_duration, sampling_rate)
        elif bit == '1':
            # print(frequency_1)
            wave = generate_sine_wave(frequency_1, bit_duration, sampling_rate)
        else:
            # print(frequency_null)
            wave = generate_sine_wave(frequency_null, bit_duration, sampling_rate)
        signal = np.concatenate((signal, wave))
    return signal


def transmit_signal(signal):
    """ Sends the audio signal through the speakers. """
    p = pyaudio.PyAudio()
    stream = p.open(format=pyaudio.paFloat32, channels=1, rate=SAMPLE_RATE, output=True)
    stream.write(signal.astype(np.float32).tobytes())
    stream.stop_stream()
    stream.close()
    p.terminate()

def detect_frequency(audio_segment, sampling_rate):
    """Detects the peak frequency in the given audio segment using FFT."""
    audio_data = np.frombuffer(audio_segment, dtype=np.float32)
    fft_result = np.fft.fft(audio_data)
    freqs = np.fft.fftfreq(len(fft_result), 1 / sampling_rate)
    peak_freq = freqs[np.argmax(np.abs(fft_result))]
    return abs(peak_freq)


def listen_for_rts(expected_receiver):
    """ Listens for a valid RTS signal intended for this node """
    p = pyaudio.PyAudio()
    stream = p.open(format=pyaudio.paFloat32, channels=1, rate=SAMPLE_RATE, input=True, frames_per_buffer=CHUNK_SIZE)
    print("Listening for RTS signal...")

    rts_message = ""
    valid_signal_received = False
    count = 0
    count2 = 0

    while True:
        audio_data = stream.read(CHUNK_SIZE)
        trash = stream.read(CHUNK_SIZE)
        audio_data = np.frombuffer(audio_data, dtype=np.float32)
        peak_freq = detect_frequency(audio_data, SAMPLE_RATE)
        print(peak_freq)
        if count2 >= 2:
            if (abs(peak_freq - FREQ_1) < FREQ_TOLERANCE) or (abs(peak_freq - FREQ_2) < FREQ_TOLERANCE) :
                if (abs (peak_freq - FREQ_1) < FREQ_TOLERANCE):
                    rts_message += '0'
                else:
                    rts_message += '1'
                # print(rts_message)
            else:
                rts_message = ""
                count2 = 0
            if len(rts_message)  >= 8:
                break
        else:
            if abs(peak_freq - FREQ_3) < FREQ_TOLERANCE:
                rts_message += 'X'
                valid_signal_received = True
                # print(rts_message)
                count2+=1
            else:
                rts_message = ""
                count2 = 0
                # print("guruignu")

    stream.stop_stream()
    stream.close()
    p.terminate()

    # Check if a valid signal was received and the CTS message is complete
    if valid_signal_received and len(rts_message) == 8:
        rts_ack = rts_message[2:4]
        sender  = int(rts_message[4:6],2)
        receiver  = int(rts_message[6:8],2)   # First 4 bits (RTS acknowledgment code)
        if rts_ack == '00':
            if receiver == expected_receiver or receiver == 0:
                print("Valid RTS signal received.")
                return (receiver, sender)
            else:
                print("RTS received but not intended for this node.")
    else:
        print("No valid RTS signal received or message incomplete.")
    return False



def send_cts(sender, receiver):
    cts_message = 'XX'+'01'+f'{sender:02b}'+f'{receiver:02b}'
    print(cts_message)
    audio_signal = encode_bits(cts_message, FREQ_1,FREQ_2, FREQ_3, BIT_DURATION, SAMPLE_RATE)
    print(f"Node {receiver}: Sending CTS to Node {sender}...")
    transmit_signal(audio_signal)
    return True

def receive_message(sender, receiver):
    """ Listens for the actual message after CTS has been sent. """
    timeout = 4*CONS
    p = pyaudio.PyAudio()
    stream = p.open(format=pyaudio.paFloat32, channels=1, rate=SAMPLE_RATE, input=True, frames_per_buffer=CHUNK_SIZE)
    print("Listening for message...")
    last_valid_signal_time = time.time()
    count = 0
    message = ""
    while True:
        audio_data = stream.read(CHUNK_SIZE)
        trash = stream.read(CHUNK_SIZE)
        audio_data = np.frombuffer(audio_data, dtype=np.float32)
        peak_freq = detect_frequency(audio_data, SAMPLE_RATE)
        print(peak_freq)
        if (abs(peak_freq - FREQ_1) < FREQ_TOLERANCE) or (abs(peak_freq - FREQ_2) < FREQ_TOLERANCE) :
            if (abs (peak_freq - FREQ_1) < FREQ_TOLERANCE):
                message += '0'
                last_valid_signal_time = time.time()
            else:
                message += '1'
                last_valid_signal_time = time.time()
        elif abs(peak_freq - FREQ_3) < FREQ_TOLERANCE:
            last_valid_signal_time = time.time()
            count = count + 1
        else:
            if time.time() - last_valid_signal_time > timeout:  # 2-second window without valid signal
                break
    stream.stop_stream()
    stream.close()
    p.terminate()

    return message


def send_ack(receiver, sender):
    """ Sends an ACK signal back to the sender after receiving the message. """
    print(f"Node {receiver}: Sending ACK to Node {sender}...")
    ack_message = '11'  # Simulated ACK message
    audio_signal = encode_bits(ack_message, FREQ_1, FREQ_2, FREQ_3, BIT_DURATION, SAMPLE_RATE)
    transmit_signal(audio_signal)

def handle_rts(receiver):
    """ Main handler function for receiving and processing an RTS, message, and sending ACK. """
    while True:
        rts_data = listen_for_rts(receiver)
        if rts_data:
            # Simulate extracting sender ID and NAV vector (normally from the RTS)
            (receiver1,sender) = rts_data
            # Send CTS response
            time.sleep(SIFS_DURATION)
            send_cts(receiver1, sender)
            ts = (3.8*CONS)
            time.sleep(ts)  # Wait SIFS before receiving the message
            # Listen for the actual message
            message = receive_message( sender, receiver)
            if len(message) > 0 :  # Check if the message length matches the expected length
                # Send ACK after receiving the valid message
                send_ack(receiver, sender)
                formatted_timestamp = current_timestamp.strftime('%Y-%m-%d %H:%M:%S')
                print(f"For node {receiver1}, message {message} received at time {formatted_timestamp} and ACK sent to Node {sender}.")
                print(f"Message: {message}")
            else:
                print(f"Node {receiver1}: Invalid message length. Restarting...")
            print("Restarting listening loop...")

# Assuming we are creating a node with ID 2
receiver_node_id = 1
handle_rts(receiver_node_id)
