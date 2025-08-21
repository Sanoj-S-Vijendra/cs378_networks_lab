import numpy as np
import pyaudio
import time
import random
from datetime import datetime

# Constants for audio transmission/reception
current_timestamp = datetime.now()
SAMPLE_RATE = 44100
AMPLITUDE = 0.5
CONS = 0.8
BIT_DURATION = 0.5*CONS
CHUNK_SIZE = int(SAMPLE_RATE*BIT_DURATION)
SIFS_DURATION = 4.0*CONS # Short Interframe Space
DIFS_DURATION = 0.2  # DIFS (before RTS transmission)
ACK_TIMEOUT = 4*CONS  # Timeout waiting for ACK
FREQ_1 = 1000  # Frequency used by user 1
FREQ_2 = 2500  # Frequency used by user 2
FREQ_3 = 3600  # Frequency used by user 3
FREQ_TOLERANCE = 50  # Allowed frequency error

def listen_for_signals(duration, node):
    """ Listens for audio signals for a specified duration. Returns True if no signal detected (channel free). """
    p = pyaudio.PyAudio()
    stream = p.open(format=pyaudio.paFloat32, channels=1, rate=SAMPLE_RATE, input=True, frames_per_buffer=CHUNK_SIZE)
    
    print("Listening for signals...")
    free_time = 0
    time.sleep(duration)
    ft = ((4.5 + ((2.5)*node.node_id))*0.8)
    while free_time < ft:
        data = stream.read(CHUNK_SIZE)
        audio_data = np.frombuffer(data, dtype=np.float32)
        peak_freq = detect_frequency(audio_data, SAMPLE_RATE)
        print(peak_freq)
        print(f'free_time {free_time}')
        if not (abs(peak_freq - FREQ_1) < FREQ_TOLERANCE or abs(peak_freq - FREQ_2) < FREQ_TOLERANCE or abs(peak_freq - FREQ_3) < FREQ_TOLERANCE):
            free_time += CHUNK_SIZE / SAMPLE_RATE
        else:
            free_time = 0
        if free_time >= ft:  # Channel is free for 2 seconds
            stream.stop_stream()
            stream.close()
            p.terminate()
            return True
    
    stream.stop_stream()
    stream.close()
    p.terminate()
    return False


def decode_signal(signal):
    bits = []
    chunk_size = int(SAMPLE_RATE * BIT_DURATION)
    for i in range(0, len(signal), chunk_size):
        chunk = signal[i:i + chunk_size]
        fft = np.fft.fft(chunk)
        frequencies = np.fft.fftfreq(len(chunk), 1/SAMPLE_RATE)
        peak_freq = abs(frequencies[np.argmax(np.abs(fft))])
        # print(peak_freq)
        if abs(peak_freq - FREQ_1) < 50:
            bits.append('0')
        elif abs(peak_freq - FREQ_2) < 50:
            bits.append('1')
        elif abs(peak_freq - FREQ_3) < 50:
            bits.append('X')
    return ''.join(bits)


def listen_signals_for_cts(timeout, expected_sender, expected_receiver):
    """ Listens for a valid CTS signal intended for this node within the timeout period. """
    p = pyaudio.PyAudio()
    stream = p.open(format=pyaudio.paFloat32, channels=1, rate=SAMPLE_RATE, input=True, frames_per_buffer=CHUNK_SIZE)
    print("Listening for CTS signal...")

    last_valid_signal_time = time.time()
    cts_message = ""
    valid_signal_received = False
    count = 0
    count2 = 0

    while True:
        audio_data = stream.read(CHUNK_SIZE)
        audio_data = np.frombuffer(audio_data, dtype=np.float32)
        trash = stream.read(CHUNK_SIZE)
        peak_freq = detect_frequency(audio_data, SAMPLE_RATE)
        print(peak_freq)
        if count2 >= 2:
            if (abs(peak_freq - FREQ_1) < FREQ_TOLERANCE) or (abs(peak_freq - FREQ_2) < FREQ_TOLERANCE) :
                if (abs (peak_freq - FREQ_1) < FREQ_TOLERANCE):
                    cts_message += '0'
                    last_valid_signal_time = time.time()
                else:
                    cts_message += '1'
                    last_valid_signal_time = time.time()
            if time.time() - last_valid_signal_time > timeout:  # 2-second window without valid signal
                    break
        else:
            if abs(peak_freq - FREQ_3) < FREQ_TOLERANCE:
                cts_message += 'X'
                valid_signal_received = True
                last_valid_signal_time = time.time()
                count2 = count2+1
            else:
                if time.time() - last_valid_signal_time > timeout:  # 2-second window without valid signal
                    break

    stream.stop_stream()
    stream.close()
    p.terminate()

    # Check if a valid signal was received and the CTS message is complete
    if valid_signal_received and len(cts_message) == 8:
        cts_ack = cts_message[2:4]
        sender  = int(cts_message[4:6], 2)
        receiver  = int(cts_message[6:8],2)   # First 4 bits (RTS acknowledgment code)
        if cts_ack == '01':
            if sender == expected_sender:
                print("Valid CTS signal received.")
                return True
            else:
                print("CTS received but not intended for this node.")
    else:
        print("No valid CTS signal received or message incomplete.")
    return False


def listen_signals_for_ack(timeout, node):
    """ Listens for a valid ACK signal within the timeout period and verifies if it indicates a successful transmission. """
    p = pyaudio.PyAudio()
    stream = p.open(format=pyaudio.paFloat32, channels=1, rate=SAMPLE_RATE, input=True, frames_per_buffer=CHUNK_SIZE)

    print("Listening for ACK signal...")
    last_valid_signal_time = time.time()
    ack_message = ""
    valid_signal_received = False

    # Start listening for the signal
    while True:
        audio_data = stream.read(CHUNK_SIZE)
        thrash = stream.read(CHUNK_SIZE)
        audio_data = np.frombuffer(audio_data, dtype = np.float32)
        peak_freq = detect_frequency(audio_data, SAMPLE_RATE)
        print(peak_freq)

        if abs(peak_freq - FREQ_1) < FREQ_TOLERANCE:
            ack_message += '0'
            valid_signal_received = True
            last_valid_signal_time = time.time()
        elif abs(peak_freq - FREQ_2) < FREQ_TOLERANCE:
            ack_message += '1'
            valid_signal_received = True
            last_valid_signal_time = time.time()
        else:
            # Timeout check
            if time.time() - last_valid_signal_time > timeout:  # No valid signal for 'timeout' seconds
                print("No valid signal detected for 4 seconds. Aborting.")
                break

    # Stop the audio stream
    stream.stop_stream()
    stream.close()
    p.terminate()

    # Check if a valid signal was received and if the ACK message is complete
    if valid_signal_received :
        ack_code = ack_message[:2]  # First 4 bits represent the ACK code
        if ack_code == '11':  # Assuming '1111' is the ACK_OK code
            print("Valid ACK signal received. Transmission successful.")
            return True
    else:
        print("No valid ACK signal received or message incomplete.")
    return False

def detect_frequency(audio_segment, sampling_rate):
    """Detects the peak frequency in the given audio segment using FFT."""
    audio_data = np.frombuffer(audio_segment, dtype=np.float32)
    fft_result = np.fft.fft(audio_data)
    freqs = np.fft.fftfreq(len(audio_segment), 1 / sampling_rate)
    peak_freq = freqs[np.argmax(np.abs(fft_result))]
    return abs(peak_freq)
# def trash(frequency, duration, sampling_rate)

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
    p = pyaudio.PyAudio()
    stream = p.open(format=pyaudio.paFloat32, channels=1, rate=SAMPLE_RATE, output=True)
    stream.write(signal.astype(np.float32).tobytes())
    stream.stop_stream()
    stream.close()
    p.terminate()

def generate_rts(sender, receiver):
    rts_message = 'XX'+'00'+f'{sender:02b}'+f'{receiver:02b}'
    print(f"RTS Message: {rts_message}")
    return rts_message

def send_rts(sender, receiver):
    rts_message = generate_rts(sender, receiver)
    audio_signal = encode_bits(rts_message, FREQ_1, FREQ_2, FREQ_3, BIT_DURATION, SAMPLE_RATE)
    
    print(f"Node {sender}: Sending RTS to Node {receiver}...")
    transmit_signal(audio_signal)
    
    time.sleep(SIFS_DURATION)
    print(f"Node {sender}: Waiting for CTS from Node {receiver}...")
    
    if listen_signals_for_cts(4*CONS, receiver, sender):  # Pass the expected receiver node ID
        print(f"Node {sender}: CTS received from Node {receiver}.")
        return True
    else:
        print(f"Node {sender}: No CTS received.")
        return False

def send_message_with_rts(node, recipient_id, message):
    max_retries = 15
    retry_count = 0
    backoff_base = 0.5  # Base backoff time

    while retry_count < max_retries:
        if listen_for_signals(DIFS_DURATION, node):  # Check channel for DIFS duration
            if send_rts(node.node_id, recipient_id):
                message = 'X'+message+'X'
                audio_signal = encode_bits(message, FREQ_1, FREQ_2, FREQ_3, BIT_DURATION, SAMPLE_RATE)

                transmit_signal(audio_signal)
                formatted_timestamp = current_timestamp.strftime('%Y-%m-%d %H:%M:%S')
                print(f"From node {node.node_id}, message {message} sent to node {recipient_id} at time {formatted_timestamp}. Waiting for ACK...")
                time.sleep(4*CONS)

                if listen_signals_for_ack(ACK_TIMEOUT, node):  # Simulate ACK reception
                    print(f"Node {node.node_id}: ACK received. Transmission successful.")
                    return True
                else:
                    print(f"Node {node.node_id}: No ACK received. Retrying...")
                    backoff_time = random.uniform(backoff_base, backoff_base * 2 ** retry_count)
                    print(f"Backing off for {backoff_time:.2f} seconds...")
                    time.sleep(backoff_time)
                    retry_count += 1
            else:
                backoff_time = random.uniform(backoff_base, backoff_base * 2 ** retry_count)
                print(f"Backing off for {backoff_time:.2f} seconds...")
                time.sleep(backoff_time)
                retry_count += 1
        else:
            print("Channel is busy")

    print(f"Node {node.node_id}: Failed to send message after {max_retries} retries.")
    return False

class Node:
    def __init__(self, node_id):
        self.node_id = node_id
        self.message_queue = []

    def enqueue_message(self, recipient_id, message):
        self.message_queue.append((recipient_id, message))
        print(f"Message queued for Node {recipient_id}: {message}")

    def send_messages(self):
        while self.message_queue:
            input("Press Enter to check the channel and send the next message...")
            recipient_id, message = self.message_queue.pop(0)    # pop(0), can this be error
            send_message_with_rts(self, recipient_id, message)
        print("Queue is empty. Exiting...")

    def input_messages(self):
        while True:
            message = input(f"Node {self.node_id}, enter binary message to send (or 'exit' to stop): ")
            if message.lower() == 'exit':
                break
            if all(bit in '01' for bit in message):
                recipient_id = int(input("Enter recipient node ID (0, 1, 2, or 3): "))
                if recipient_id in (0, 1, 2, 3):
                    self.enqueue_message(recipient_id, message)
                else:
                    print("Invalid recipient. Please try again.")
            else:
                print("Message must be binary (0s and 1s).")

# Instantiate your node
your_node = Node(1)  # Replace with your assigned node ID

# Start input loop for your node
your_node.input_messages()

# After input is done, send messages from the queue
your_node.send_messages()
