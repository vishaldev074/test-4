import streamlit as st
import os
import tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from gtts import gTTS
from moviepy.editor import ImageClip, AudioFileClip, CompositeVideoClip, CompositeAudioClip, concatenate_videoclips, afx

# --- Helper Logic: Text Graphics Generation ---

def create_text_overlay(text, width=1280, height=720, font_size=80, color=(255, 255, 255)):
    """Generates a transparent image with centered text to use as a MoviePy overlay."""
    img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    try:
        font = ImageFont.truetype("arialbd.ttf", font_size)
    except IOError:
        font = ImageFont.load_default(size=font_size)
        
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    
    x = (width - text_w) / 2
    y = (height - text_h) / 2
    
    # Text shadow for cinematic visibility
    draw.text((x+4, y+4), text, font=font, fill=(0, 0, 0, 200))
    draw.text((x, y), text, font=font, fill=color)
    
    temp_img_path = tempfile.NamedTemporaryFile(delete=False, suffix=".png").name
    img.save(temp_img_path)
    return temp_img_path

def generate_ai_voice(text, lang='en'):
    """Synthesizes text into an audio file."""
    tts = gTTS(text=text, lang=lang, slow=False)
    temp_audio_path = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3").name
    tts.save(temp_audio_path)
    return temp_audio_path

def resize_and_crop(pil_img, target_width=1280, target_height=720):
    """Resizes and center-crops images to maintain uniform aspect ratios."""
    img_ratio = pil_img.width / pil_img.height
    target_ratio = target_width / target_height
    
    if img_ratio > target_ratio:
        # Image is wider than target
        new_width = int(target_height * img_ratio)
        img = pil_img.resize((new_width, target_height), Image.Resampling.LANCZOS)
        left = (new_width - target_width) / 2
        img = img.crop((left, 0, left + target_width, target_height))
    else:
        # Image is taller than target
        new_height = int(target_width / img_ratio)
        img = pil_img.resize((target_width, new_height), Image.Resampling.LANCZOS)
        top = (new_height - target_height) / 2
        img = img.crop((0, top, target_width, top + target_height))
        
    return img

# --- Application User Interface ---

st.set_page_config(page_title="AI Celebration Video Studio", page_icon="🎉", layout="wide")
st.title("🎉 AI Celebration Video Studio")
st.write("Generate personalized birthday, anniversary, and event videos using your photos, custom messages, and music.")

tab1, tab2, tab3, tab4 = st.tabs(["📸 1. Photos", "✍️ 2. Event Details", "🎵 3. Audio & Music", "🎬 4. Render Video"])

# --- Tab 1: Photos ---
with tab1:
    st.header("Upload Celebration Photos")
    st.write("Upload the images you want to feature in the slideshow. They will be automatically scaled to fit a 720p HD frame.")
    uploaded_photos = st.file_uploader("Upload Images (JPG, PNG)", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
    
    if uploaded_photos:
        st.success(f"{len(uploaded_photos)} images ready for the timeline.")
        cols = st.columns(min(len(uploaded_photos), 5))
        for idx, img in enumerate(uploaded_photos[:5]):
            with cols[idx]:
                st.image(img, use_container_width=True)
        if len(uploaded_photos) > 5:
            st.info(f"...and {len(uploaded_photos) - 5} more images.")

# --- Tab 2: Event Details ---
with tab2:
    st.header("Customize Event Details")
    event_type = st.selectbox("Event Type", ["Birthday", "Anniversary", "Graduation", "Farewell", "Achievement", "Custom Event"])
    recipient_name = st.text_input("Recipient's Name", placeholder="e.g., Rahul")
    custom_heading = st.text_input("Main Celebration Heading", value=f"Happy {event_type}!" if event_type != "Custom Event" else "Let's Celebrate!")
    personalized_message = st.text_area("Personalized Message (Displays at the end)", placeholder="Wishing you success, health, and happiness!")

# --- Tab 3: Audio & Music ---
with tab3:
    st.header("Audio & Narration Track")
    
    st.subheader("1. Voice Wishes")
    voice_option = st.radio("Voice Message Option", ["No Voiceover", "Generate AI Voice", "Upload Audio Recording"])
    
    temp_voice_path = None
    if voice_option == "Generate AI Voice":
        ai_script = st.text_area("AI Script", value=f"{custom_heading} {recipient_name}! {personalized_message}")
    elif voice_option == "Upload Audio Recording":
        uploaded_voice = st.file_uploader("Upload MP3/WAV Voice Recording", type=["mp3", "wav"])
        if uploaded_voice:
            tfile = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
            tfile.write(uploaded_voice.read())
            temp_voice_path = tfile.name
            st.audio(temp_voice_path)

    st.markdown("---")
    st.subheader("2. Background Music")
    uploaded_bgm = st.file_uploader("Upload Background Song (MP3, WAV)", type=["mp3", "wav"])
    bgm_volume = st.slider("Background Music Volume", 0.0, 1.0, 0.2, 0.05)
    
    temp_bgm_path = None
    if uploaded_bgm:
        mfile = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
        mfile.write(uploaded_bgm.read())
        temp_bgm_path = mfile.name

# --- Tab 4: Render Engine ---
with tab4:
    st.header("Generate Event Video")
    img_duration = st.slider("Duration per Photo (Seconds)", 2, 6, 3)
    transition = st.selectbox("Transition Effect", ["Crossfade", "Cut"])
    
    if st.button("🎬 Render Final Video", type="primary"):
        if not uploaded_photos:
            st.error("Please upload at least one photo in Step 1.")
        else:
            with st.spinner("Initializing Render Engine. This may take a few minutes..."):
                try:
                    temp_files_to_cleanup = []
                    image_clips = []
                    
                    st.toast("Normalizing and cropping images...")
                    for idx, photo in enumerate(uploaded_photos):
                        img = Image.open(photo).convert("RGB")
                        img = resize_and_crop(img, 1280, 720)
                        
                        temp_img = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg").name
                        img.save(temp_img, format="JPEG", quality=90)
                        temp_files_to_cleanup.append(temp_img)
                        
                        clip = ImageClip(temp_img).set_duration(img_duration)
                        # Add crossfade transition if selected
                        if transition == "Crossfade" and idx > 0:
                            clip = clip.crossfadein(1.0).set_start(idx * img_duration - 1.0)
                        elif transition == "Crossfade" and idx == 0:
                            clip = clip.set_start(0)
                            
                        image_clips.append(clip)
                    
                    st.toast("Composing video timeline...")
                    if transition == "Crossfade":
                        final_video = CompositeVideoClip(image_clips).set_duration(len(uploaded_photos) * img_duration - (len(uploaded_photos)-1)*1.0)
                    else:
                        final_video = concatenate_videoclips(image_clips, method="compose")
                    
                    st.toast("Generating text overlays...")
                    # 1. Opening Title Overlays
                    if custom_heading and recipient_name:
                        title_text = f"{custom_heading}\n{recipient_name}"
                        title_img = create_text_overlay(title_text, 1280, 720, 100)
                        temp_files_to_cleanup.append(title_img)
                        
                        title_clip = ImageClip(title_img).set_duration(min(4.0, final_video.duration)).crossfadein(1.0).crossfadeout(1.0)
                        final_video = CompositeVideoClip([final_video, title_clip.set_position("center")])
                    
                    # 2. Closing Message Overlay
                    if personalized_message:
                        msg_img = create_text_overlay(personalized_message, 1280, 720, 60, color=(255, 230, 150))
                        temp_files_to_cleanup.append(msg_img)
                        
                        # Show message during the last 4 seconds
                        msg_start = max(0, final_video.duration - 4.0)
                        msg_clip = ImageClip(msg_img).set_duration(4.0).set_start(msg_start).crossfadein(1.0)
                        final_video = CompositeVideoClip([final_video, msg_clip.set_position("center")])
                    
                    st.toast("Mixing audio tracks...")
                    audio_layers = []
                    
                    # Process Voiceover
                    if voice_option == "Generate AI Voice" and ai_script:
                        temp_voice_path = generate_ai_voice(ai_script)
                        temp_files_to_cleanup.append(temp_voice_path)
                        voice_clip = AudioFileClip(temp_voice_path).volumex(1.5).set_start(0.5)
                        audio_layers.append(voice_clip)
                    elif temp_voice_path:
                        voice_clip = AudioFileClip(temp_voice_path).volumex(1.5).set_start(0.5)
                        temp_files_to_cleanup.append(temp_voice_path)
                        audio_layers.append(voice_clip)
                        
                    # Process Background Music
                    if temp_bgm_path:
                        bgm_clip = AudioFileClip(temp_bgm_path).volumex(bgm_volume)
                        if bgm_clip.duration < final_video.duration:
                            bgm_clip = afx.audio_loop(bgm_clip, duration=final_video.duration)
                        else:
                            bgm_clip = bgm_clip.subclip(0, final_video.duration)
                        bgm_clip = bgm_clip.audio_fadeout(2.0)
                        temp_files_to_cleanup.append(temp_bgm_path)
                        audio_layers.append(bgm_clip)
                        
                    if audio_layers:
                        final_audio = CompositeAudioClip(audio_layers)
                        # Ensure the final audio doesn't exceed video duration
                        final_audio = final_audio.set_duration(final_video.duration)
                        final_video = final_video.set_audio(final_audio)

                    st.toast("Rendering H.264 MP4 container...")
                    output_path = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4").name
                    
                    final_video.write_videofile(
                        output_path, 
                        fps=24, 
                        codec="libx264", 
                        audio_codec="aac",
                        threads=4,
                        preset="ultrafast",
                        logger=None
                    )
                    
                    st.balloons()
                    st.success("Celebration Video generated successfully!")
                    
                    with open(output_path, "rb") as file:
                        video_bytes = file.read()
                        
                    st.video(video_bytes)
                    st.download_button(
                        label="⬇️ Download Celebration Video",
                        data=video_bytes,
                        file_name=f"{event_type}_Celebration.mp4",
                        mime="video/mp4",
                        type="primary"
                    )

                    # Cleanup System
                    final_video.close()
                    for t_file in temp_files_to_cleanup:
                        if os.path.exists(t_file):
                            os.remove(t_file)
                    if os.path.exists(output_path):
                        os.remove(output_path)

                except Exception as e:
                    st.error(f"Render pipeline execution error: {e}")
