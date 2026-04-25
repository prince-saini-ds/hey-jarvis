# agent.py
"""
Robust agent.py with compatibility fallbacks for different livekit versions.
Designed to reduce self-voice feedback by:
 - enabling echo/noise cancellation when available
 - disabling duplex mode (mic while TTS plays) where possible
 - providing RealtimeCapabilities(manual_function_calls=True) for versions that require it
"""

from dotenv import load_dotenv
import threading
import traceback

from livekit import agents
from livekit.agents import AgentSession, Agent, RoomInputOptions
from livekit.plugins import noise_cancellation

# Try to import google plugin module in a safe way (versions differ)
try:
    from livekit.plugins import google
    GOOGLE_MODULE_AVAILABLE = True
except Exception as e:
    print("Warning: livekit.plugins.google import failed:", e)
    google = None
    GOOGLE_MODULE_AVAILABLE = False

# Local tools / prompts (adjust imports to your file names)
from Jarvis_prompts import behavior_prompts, Reply_prompts
from Jarvis_google_search import google_search, get_current_datetime
from jarvis_get_whether import get_weather
from Jarvis_window_CTRL import open, close, folder_file
from Jarvis_file_opner import operate_comand
from keyboard_mouse_CTRL import (
    move_cursor_tool, mouse_click_tool, scroll_cursor_tool, type_text_tool,
    press_key_tool, swipe_gesture_tool, press_hotkey_tool, control_volume_tool
)

load_dotenv()

# ---------------- Build audio_options safely ----------------
audio_options = {}
try:
    if GOOGLE_MODULE_AVAILABLE:
        # Try to detect AudioConfig class exposed by plugin
        AudioConfig = getattr(google, "AudioConfig", None) or getattr(google, "audio", None)
        if AudioConfig and callable(AudioConfig):
            # Try to construct the object; different versions may accept different args
            try:
                audio_cfg = AudioConfig(
                    model="google",
                    enable_automatic_punctuation=True,
                    enable_noise_cancellation=True,
                    enable_echo_cancellation=True,
                    enable_speaker_diarization=False,
                )
                audio_options['audio_config'] = audio_cfg
                print("Using google.AudioConfig instance for audio options.")
            except TypeError:
                # Some signatures differ; fallback to dict-style
                audio_options['audio_settings'] = {
                    "model": "google",
                    "enable_automatic_punctuation": True,
                    "enable_noise_cancellation": True,
                    "enable_echo_cancellation": True,
                    "enable_speaker_diarization": False,
                }
                print("Used dict-style audio_settings (AudioConfig args mismatch).")
        else:
            # No AudioConfig class: use generic dict flags
            audio_options['audio_settings'] = {
                "model": "google",
                "enable_automatic_punctuation": True,
                "enable_noise_cancellation": True,
                "enable_echo_cancellation": True,
                "enable_speaker_diarization": False,
            }
            print("google plugin present but no AudioConfig class — using audio_settings dict.")
    else:
        # google plugin not available — best-effort generic options
        audio_options['audio_settings'] = {
            "enable_noise_cancellation": True,
            "enable_echo_cancellation": True
        }
        print("google plugin not available — using minimal audio settings.")
except Exception as e:
    print("Error while preparing audio options:", e)
    traceback.print_exc()
    audio_options['audio_settings'] = {
        "enable_noise_cancellation": True,
        "enable_echo_cancellation": True
    }

# Try to disable duplex (mic while TTS plays). If unsupported, AgentSession creation will fallback.
audio_options['enable_duplex_mode'] = False

# ---------------- Agent class ----------------
class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=behavior_prompts,
                         tools=[
                             google_search,
                             get_current_datetime,
                             get_weather,
                             open,
                             close,
                             folder_file,
                             operate_comand,
                             move_cursor_tool,
                             mouse_click_tool,
                             scroll_cursor_tool,
                             type_text_tool,
                             press_key_tool,
                             press_hotkey_tool,
                             control_volume_tool,
                             swipe_gesture_tool
                         ])

# ---------------- entrypoint ----------------
async def entrypoint(ctx: agents.JobContext):
    # Create a RealtimeModel safely with capabilities if required by installed livekit
    realtime_llm = None
    try:
        if GOOGLE_MODULE_AVAILABLE and hasattr(google, "beta") and hasattr(google.beta, "realtime"):
            rt = google.beta.realtime

            # If a RealtimeCapabilities class exists and requires manual_function_calls, provide it
            caps_obj = None
            try:
                RealtimeCapabilities = getattr(rt, "RealtimeCapabilities", None)
                if RealtimeCapabilities:
                    # Many versions now require manual_function_calls arg
                    try:
                        caps_obj = RealtimeCapabilities(manual_function_calls=True)
                        print("Created RealtimeCapabilities(manual_function_calls=True).")
                    except TypeError:
                        # maybe signature accepts defaults; try without arg
                        try:
                            caps_obj = RealtimeCapabilities()
                            print("Created RealtimeCapabilities() without manual_function_calls.")
                        except Exception as inner_e:
                            print("Could not instantiate RealtimeCapabilities:", inner_e)
                            caps_obj = None
                else:
                    print("RealtimeCapabilities not present in this livekit version.")
            except Exception as e:
                print("Error checking RealtimeCapabilities:", e)

            # Build args for RealtimeModel
            realtime_kwargs = {"voice": "Charon"}
            if caps_obj is not None:
                realtime_kwargs["capabilities"] = caps_obj

            try:
                realtime_llm = rt.RealtimeModel(**realtime_kwargs)
                print("RealtimeModel created with kwargs:", realtime_kwargs)
            except TypeError as te:
                print("RealtimeModel init TypeError (retrying minimal):", te)
                realtime_llm = rt.RealtimeModel(voice="Charon")
        else:
            print("google.beta.realtime not available; trying to use google directly if possible.")
            # last-resort: attempt to access common entrypoints
            if GOOGLE_MODULE_AVAILABLE and hasattr(google, "RealtimeModel"):
                try:
                    realtime_llm = google.RealtimeModel(voice="Charon")
                except Exception as e:
                    print("Could not create google.RealtimeModel:", e)
    except Exception as e:
        print("Unexpected error while building realtime model:", e)
        traceback.print_exc()

    # If we still don't have a realtime_llm, try creating a simple placeholder or raise
    if realtime_llm is None:
        raise RuntimeError("Could not create realtime LLM object from livekit.google plugin. Check livekit version.")

    # Create AgentSession with audio options, with fallbacks for different AgentSession signatures
    session = None
    try:
        # Primary attempt: pass audio options as prepared earlier
        session_kwargs = {"llm": realtime_llm}
        session_kwargs.update(audio_options or {})
        session = AgentSession(**session_kwargs)
        print("AgentSession created with session_kwargs keys:", list(session_kwargs.keys()))
    except TypeError as te:
        print("AgentSession init TypeError, retrying with reduced kwargs:", te)
        # Try safer minimal kwargs
        try:
            session = AgentSession(llm=realtime_llm)
            print("AgentSession created with minimal kwargs.")
        except Exception as e:
            print("Failed to create AgentSession with minimal kwargs:", e)
            traceback.print_exc()
            raise

    # Start the session
    try:
        await session.start(
            room=ctx.room,
            agent=Assistant(),
            room_input_options=RoomInputOptions(
                noise_cancellation=noise_cancellation.BVC(),
                video_enabled=True
            ),
        )
    except Exception as e:
        print("Error while starting session:", e)
        traceback.print_exc()
        raise

    # Connect, then generate reply
    await ctx.connect()
    await session.generate_reply(instructions=Reply_prompts)

# ---------------- CLI runner ----------------
if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
