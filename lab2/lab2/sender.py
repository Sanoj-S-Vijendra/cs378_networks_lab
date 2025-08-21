import pyaudio
import numpy as np


#---- polynomial division --------#
#using generator polynomial#
def polynomial_division(dividend, divisor):
    dividend = dividend.copy()
    divisor_length = len(divisor)
    
    while len(dividend) >= divisor_length:
        if dividend[0] == 1:
            for i in range(divisor_length):
                dividend[i] ^= divisor[i]
        dividend = dividend[1:]
    
    return dividend

#---- generate codeword just append remainder to dataword ----#
#-- for this we send the dataword appended with (crc_length-1)*0 to the dataword---#
#--- sent it through the polynomial division---#
def generate_codeword(dataword, generator_polynomial):
    crc_length = len(generator_polynomial) - 1
    dataword_shifted = np.append(dataword, np.zeros(crc_length, dtype=int))
    remainder = polynomial_division(dataword_shifted, generator_polynomial)
    codeword = np.append(dataword, remainder)
    return codeword


#--- to generate sine wave for particular frequency ---#
#-- duration and sampling_rate ---#
def generate_sine_wave(frequency, duration, sampling_rate):
    t = np.linspace(0, duration, int(sampling_rate * duration), False)
    wave = np.sin(2 * np.pi * frequency * t)
    return wave


#--- encode the bits into a sine wave signal ---#
#--- like combining all signals to create a wave signal ---#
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

def main():
    # Parameters
    bit_duration = 0.5 # Duration of each bit in seconds
    sampling_rate = 44100  # Sampling rate in Hz
    frequency_0 = 1000  # Frequency for bit 0
    frequency_1 = 2500 # Frequency for bit 1
    frequency_null = 4100 #frequency for bit null
    
    # User inputs
    dataword_input = input("Enter the dataword (e.g., 101010): ").strip()
    generator_polynomial_input = [1, 0, 1, 0, 1, 1, 1, 0, 0, 1, 1]
    # --- x^10 + x^8 + x^6 + x^5 + x^4 + x^1 + 1 --- #
    error_indices = list(map(int, input("Enter space-separated error indices (e.g., 1 3): ").split()))
    
    # Convert input strings to arrays of integers
    dataword = np.array([int(bit) for bit in dataword_input])
    generator_polynomial = np.array(generator_polynomial_input)
    
    # Generate codeword
    codeword = generate_codeword(dataword, generator_polynomial)
    codeword_str = ''.join(map(str, codeword))
    print(f"Original codeword: {codeword_str}")
    
    # Flip bits in the codeword
    codeword_list = list(codeword_str)
    for i in error_indices:
        if i < len(codeword_list):
            codeword_list[i-1] = '1' if codeword_list[i-1] == '0' else '0'
    flipped_codeword = ''.join(codeword_list)
    flipped_codeword = 'XXXX' + flipped_codeword + 'XX'
    print(f"Flipped codeword that is sent through channel: {flipped_codeword}")
    
    # Encode bits into audio signal
    signal = encode_bits(flipped_codeword, frequency_0, frequency_1,frequency_null, bit_duration, sampling_rate)
    
    # Play the signal
    p = pyaudio.PyAudio()
    stream = p.open(format=pyaudio.paFloat32, channels=1, rate=sampling_rate, output=True)
    stream.write(signal.astype(np.float32).tobytes())
    stream.stop_stream()
    stream.close()
    p.terminate()

if __name__ == "__main__":
    main()
