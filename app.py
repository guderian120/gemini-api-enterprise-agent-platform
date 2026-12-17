import os
import streamlit as st
from google import genai
from google.genai.types import HttpOptions
import logging
from google.cloud import logging as cloud_logging

# configure logging
logging.basicConfig(level=logging.INFO)
# attach a Cloud Logging handler to the root logger
log_client = cloud_logging.Client()
log_client.setup_logging()

@st.cache_resource
def init_client():
    client = genai.Client(
    vertexai=True,
    project=os.environ["GOOGLE_CLOUD_PROJECT"],
    location="global",
    http_options=HttpOptions(api_version="v1"),
)
    return client

# Initialize the app UI and gemini client
st.header("Gemini API in Agent Platform", divider="rainbow")
tab1, tab2, tab3, tab4 = st.tabs(["Story", "Marketing Campaign", "Video Playground", "Image Playground"])

# Initialize the Gemini client
client = init_client()

# Render story tab
from app_tab1 import render_story_tab
with tab1:
    render_story_tab(client)

# Render marketing campaign tab
from app_tab2 import render_mktg_campaign_tab
with tab2:
    render_mktg_campaign_tab(client)

# Render video playground tab
from app_tab3 import render_video_playground_tab
with tab3:
    render_video_playground_tab(client)

# Render image playground tab
from app_tab4 import render_image_playground_tab
with tab4:
    render_image_playground_tab(client)
