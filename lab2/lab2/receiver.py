import numpy as np
import pyaudio

# Parameters
bit_duration = 0.075 # Duration of each bit in seconds
sampling_rate = 44100  # Sampling rate in Hz
frequency_0 = 1000  # Frequency for bit 0
frequency_1 = 2500  # Frequency for bit 1
frequency_null = 4100 # Frequency for bit null

# Function to decode an audio signal into bits
def decode_signal(signal):
    bits = []
    chunk_size = int(sampling_rate * bit_duration)
    flag=0
    for i in range(0, len(signal), chunk_size):
        chunk = signal[i:i + chunk_size]
        fft = np.fft.fft(chunk)
        frequencies = np.fft.fftfreq(len(chunk), 1/sampling_rate)
        peak_freq = abs(frequencies[np.argmax(np.abs(fft))])
        # print(peak_freq)
        if abs(peak_freq - frequency_0) < 50 and flag==1:
            bits.append('0')
        elif abs(peak_freq - frequency_1) < 50 and flag==1:
            bits.append('1')
        elif abs(peak_freq - frequency_null)< 75 :
            flag=1
            continue
    return ''.join(bits)

# Function to perform polynomial division in GF(2)
def polynomial_division(dividend, divisor):
    quotient = np.zeros(len(dividend) - len(divisor) + 1, dtype=int)
    remainder = dividend.copy()

    for i in range(len(quotient)):
        if remainder[i] == 1:
            quotient[i] = 1
            for j in range(len(divisor)):
                remainder[i + j] ^= divisor[j]  # XOR operation in GF(2)

    return remainder[-(len(divisor) - 1):]  # The remainder is the CRC

# Function to correct errors in the received codeword
def correct_errors(received_codeword, generator_polynomial, crc_length):
    received_codeword_array = np.array([int(bit) for bit in received_codeword])

    # Case 1: Assume two-bit error
    for i in range(len(received_codeword)):
        for j in range(i + 1, len(received_codeword)):
            # Flip two bits at positions i and j
            flipped_codeword = list(received_codeword)
            flipped_codeword[i] = '1' if flipped_codeword[i] == '0' else '0'
            flipped_codeword[j] = '1' if flipped_codeword[j] == '0' else '0'
            flipped_codeword_array = np.array([int(bit) for bit in flipped_codeword])

            # Extract the dataword and calculate the remainder (CRC)
            dataword_with_flips = flipped_codeword_array[:-crc_length]
            dataflips_shifted = np.append(dataword_with_flips, np.zeros(crc_length, dtype=int))
            remainder = polynomial_division(dataflips_shifted, generator_polynomial)

            # If the calculated remainder matches the flipped codeword's remainder, return the dataword
            if np.array_equal(remainder, flipped_codeword_array[-crc_length:]):
                return ''.join(map(str, dataword_with_flips))

    # Case 2: Assume one-bit error
    for i in range(len(received_codeword)):
        # Flip one bit at position i
        flipped_codeword = list(received_codeword)
        flipped_codeword[i] = '1' if flipped_codeword[i] == '0' else '0'
        flipped_codeword_array = np.array([int(bit) for bit in flipped_codeword])

        # Extract the dataword and calculate the remainder (CRC)
        dataword_with_flips = flipped_codeword_array[:-crc_length]
        dataflips_shifted = np.append(dataword_with_flips, np.zeros(crc_length, dtype=int))
        remainder = polynomial_division(dataflips_shifted, generator_polynomial)

        # If the calculated remainder matches the flipped codeword's remainder, return the dataword
        if np.array_equal(remainder, flipped_codeword_array[-crc_length:]):
            return ''.join(map(str, dataword_with_flips))

    # Case 3: Assume no bit errors
    dataword = received_codeword_array[:-crc_length]
    data_shifted = np.append(dataword, np.zeros(crc_length, dtype=int))
    remainder = polynomial_division(data_shifted, generator_polynomial)

    # If the calculated remainder matches the received codeword's remainder, return the dataword
    if np.array_equal(remainder, received_codeword_array[-crc_length:]):
        return ''.join(map(str, dataword))

    # If no correction could be made, return None
    return None

# Main function for the receiver
def receiver():
    p = pyaudio.PyAudio()
    stream = p.open(format=pyaudio.paFloat32, channels=1, rate=sampling_rate, input=True, frames_per_buffer=1024)

    print("Recording... Press Ctrl+C to stop.")
    try:
        frames = []
        while True:
            data = stream.read(1024)
            frames.append(np.frombuffer(data, dtype=np.float32))
    except KeyboardInterrupt:
        print("Stopped recording.")
    
    stream.stop_stream()
    stream.close()
    p.terminate()

    # Process the recorded signal
    signal = np.concatenate(frames)
    received_bits = decode_signal(signal)
    print(f"Received Bits: {received_bits}")
    # received_bits= "0011111011011111"

    # Error correction logic
    generator_polynomial = [1, 0, 1, 0, 1, 1, 1, 0, 0, 1, 1]  # Corresponding to x^10 + x^8 + x^6 + x^5 + x^4 + x + 1
    crc_length = len(generator_polynomial) - 1

    corrected_dataword = correct_errors(received_bits, generator_polynomial, crc_length)
    
    if corrected_dataword:
        print(f"Corrected Dataword: {corrected_dataword}")
    else:
        print("No valid codeword found. Unable to correct errors.")

if __name__ == "__main__":
    receiver()
