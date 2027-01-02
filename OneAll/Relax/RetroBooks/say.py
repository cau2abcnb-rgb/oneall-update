"""Đọc một tệp chữ bằng giọng Google tiếng Việt (cần Wi-Fi). Dùng: say.py <tệp>"""
import array, os, re, sys, time
import listen, sdl2

def main():
    text = re.sub(r"[*_#`>|\[\]]", " ", open(sys.argv[1], encoding="utf-8").read())[:600].strip()
    if not text:
        return
    x, rate = listen.google(text, listen.SPEEDS.index(1.0))
    pcm = array.array("h", (int(max(-1, min(1, v)) * 32767) for v in x)).tobytes()
    if sdl2.SDL_InitSubSystem(sdl2.SDL_INIT_AUDIO):
        sys.exit("không mở được âm thanh")
    dev = sdl2.SDL_OpenAudioDevice(None, 0, sdl2.SDL_AudioSpec(rate, sdl2.AUDIO_S16SYS, 1, 1024), None, 0)
    if not dev:
        sys.exit("không mở được loa")
    sdl2.SDL_QueueAudio(dev, pcm, len(pcm))
    sdl2.SDL_PauseAudioDevice(dev, 0)
    while sdl2.SDL_GetQueuedAudioSize(dev):
        time.sleep(0.1)
    time.sleep(0.3)
    sdl2.SDL_CloseAudioDevice(dev)

if __name__ == "__main__":
    main()
