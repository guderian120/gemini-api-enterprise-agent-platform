# Gemini API in Agent Platform

A multi-tab **Streamlit** application that showcases multimodal use cases powered by the **Google Gen AI SDK** (`google-genai`) against the **Vertex AI / Agent Platform** backend. It includes text generation, image understanding, and video understanding playgrounds, streams responses from Gemini, and ships as a Docker container.

## Features

The app is organized into four top-level tabs:

| Tab | Module | What it does |
| --- | --- | --- |
| **Story** | `app_tab1.py` | Generates a short or long story from character, premise, and creativity inputs. |
| **Marketing Campaign** | `app_tab2.py` | Builds a detailed marketing campaign plan from product, audience, goal, brand voice, and budget inputs. |
| **Video Playground** | `app_tab3.py` | Answers questions about sample videos: description, highlights, and geolocation. |
| **Image Playground** | `app_tab4.py` | Multimodal image tasks: furniture recommendation, oven clock instructions, ER diagram documentation, and math equation reasoning. |

Each sub-tab shows both the **model response** and the **prompt** that was sent.

## Architecture

### High-level architecture

```mermaid
flowchart LR
    User([User / Browser])

    subgraph Container["Docker container (python:3.10, port 8080)"]
        Streamlit["Streamlit runtime<br/>app.py"]
        subgraph Tabs["Tab modules"]
            T1["app_tab1.py<br/>Story"]
            T2["app_tab2.py<br/>Marketing Campaign"]
            T3["app_tab3.py<br/>Video Playground"]
            T4["app_tab4.py<br/>Image Playground"]
        end
        Utils["response_utils.py<br/>get_gemini_response()"]
    end

    GCS[("Google Cloud Storage<br/>sample images & videos")]
    GenAI["google-genai SDK<br/>Vertex AI / Agent Platform<br/>location: global, API v1"]
    Gemini["Gemini model<br/>gemini-3.8-flash"]
    Logging["Cloud Logging<br/>google-cloud-logging"]

    User -->|HTTP| Streamlit
    Streamlit --> T1 & T2 & T3 & T4
    T1 & T2 & T3 & T4 --> Utils
    T3 & T4 -->|gs:// URIs via Part.from_uri / public URLs| GCS
    Utils -->|generate_content_stream| GenAI
    GenAI --> Gemini
    Streamlit -->|structured logs| Logging
    T1 & T2 & T3 & T4 -->|logging.info| Logging
```

### Module and dependency structure

```mermaid
flowchart TD
    app["app.py<br/>entry point"]
    client["init_client()<br/>cached genai.Client"]
    tab1["app_tab1.py"]
    tab2["app_tab2.py"]
    tab3["app_tab3.py"]
    tab4["app_tab4.py"]
    utils["response_utils.py"]
    sdk["google-genai"]
    types["google.genai.types"]
    cloudlog["google-cloud-logging"]

    app --> client
    app --> tab1 & tab2 & tab3 & tab4
    app --> cloudlog
    client --> sdk
    tab1 & tab2 & tab3 & tab4 --> utils
    tab1 & tab2 & tab3 & tab4 --> types
    tab1 & tab2 & tab3 & tab4 --> sdk
    utils --> sdk
    utils --> types
```

### Request flow

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI (tab module)
    participant Utils as response_utils
    participant Client as genai.Client (Vertex AI)
    participant Model as Gemini (gemini-3.8-flash)
    participant Log as Cloud Logging

    User->>UI: Fill form and click Generate
    UI->>UI: Build prompt, images/video Parts, GenerateContentConfig
    UI->>Utils: get_gemini_response(client, prompt, config)
    Utils->>Utils: Attach safety_settings (BLOCK_ONLY_HIGH)
    Utils->>Client: generate_content_stream(model, contents, config)
    Client->>Model: Stream generation request
    loop Streamed chunks
        Model-->>Client: Content chunk
        Client-->>Utils: chunk.text
        Utils->>Utils: Append chunk (guarded against IndexError)
    end
    Utils-->>UI: Joined response text
    UI-->>User: Render response in "Response" tab
    UI->>Log: logging.info(response)
    UI-->>User: Show prompt in "Prompt" tab
```

### Client initialization and startup

```mermaid
flowchart TD
    Start([Container start]) --> Run["streamlit run app.py<br/>--server.port=8080"]
    Run --> Logging["logging.basicConfig(INFO)<br/>Cloud Logging Client.setup_logging()"]
    Logging --> Header["Render header & 4 top-level tabs"]
    Header --> Init{"init_client cached?"}
    Init -->|no| New["genai.Client(<br/>vertexai=True,<br/>project=GOOGLE_CLOUD_PROJECT,<br/>location=global,<br/>HttpOptions api_version=v1)"]
    Init -->|yes| Reuse["Reuse cached client"]
    New --> Story
    Reuse --> Story
    Story["Render Story tab"] --> Mktg["Render Marketing Campaign tab"]
    Mktg --> Video["Render Video Playground tab"]
    Video --> Image["Render Image Playground tab"]
```

## Project structure

```text
.
├── app.py               # Entry point: logging, client init, top-level tabs
├── app_tab1.py          # Story generator tab
├── app_tab2.py          # Marketing campaign generator tab
├── app_tab3.py          # Video playground tab (3 sub-tabs)
├── app_tab4.py          # Image playground tab (4 sub-tabs)
├── response_utils.py    # Shared streaming Gemini helper + safety settings
├── requirements.txt     # Python dependencies
├── Dockerfile           # Container build & entrypoint
└── README.md
```

## Prerequisites

- A Google Cloud project with the **Vertex AI API** enabled (and the Cloud Logging API available for logging).
- **Application Default Credentials (ADC)** available to the process.
- The `GOOGLE_CLOUD_PROJECT` environment variable set to your project ID.
- IAM permissions for Cloud Logging in the runtime environment (for example `roles/logging.logWriter` for the service account).
- Network access to the sample media under `gs://cloud-training/OCBL447/gemini-app/...` used by the video and image tabs.

### Authentication: no Gemini API key required

This app does **not** use a Gemini API key (`GEMINI_API_KEY` / `GOOGLE_API_KEY`). `app.py` creates the client with `vertexai=True`, `project=GOOGLE_CLOUD_PROJECT`, and `location="global"`, so it talks to Vertex AI / Agent Platform and authenticates with Google Cloud ADC instead:

```python
client = genai.Client(
    vertexai=True,
    project=os.environ["GOOGLE_CLOUD_PROJECT"],
    location="global",
    http_options=HttpOptions(api_version="v1"),
)
```

Cloud Logging (`google.cloud.logging.Client()`) also uses the same ADC credentials. To set up credentials locally:

```bash
gcloud auth application-default login
export GOOGLE_CLOUD_PROJECT="your-gcp-project-id"
```

Alternatively, point `GOOGLE_APPLICATION_CREDENTIALS` at a service account key file, or attach a service account to your runtime (Cloud Run, GKE, GCE, etc.).

To use a Gemini API key instead, you would need to modify `init_client()` in `app.py` to remove `vertexai=True`, `project`, and `location`, pass `api_key=...` instead, and guard the Cloud Logging setup if you are not running on Google Cloud.

## Run locally

```bash
export GOOGLE_CLOUD_PROJECT="your-gcp-project-id"
gcloud auth application-default login

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Then open the URL Streamlit prints (default `http://localhost:8501`).

## Run with Docker

```mermaid
flowchart LR
    Build["docker build -t gemini-app ."] --> Image["Image: python:3.10<br/>WORKDIR /app<br/>pip install -r requirements.txt"]
    Image --> Container["docker run -p 8080:8080 \\<br/>-e GOOGLE_CLOUD_PROJECT=... gemini-app"]
    Container --> Listen["Streamlit listening on 0.0.0.0:8080"]
    Listen --> Browser([Browser on localhost:8080])
```

```bash
# Build the image
docker build -t gemini-app .

# Run with your local ADC credentials mounted (no API key env var needed)
docker run --rm -p 8080:8080 \
  -e GOOGLE_CLOUD_PROJECT="your-gcp-project-id" \
  -v ~/.config/gcloud:/root/.config/gcloud:ro \
  gemini-app
```

Then open `http://localhost:8080`.

> **Note:** The app relies on Application Default Credentials — there is no Gemini API key environment variable to set. When running in Docker, either mount ADC credentials as shown above (after `gcloud auth application-default login`), set `GOOGLE_APPLICATION_CREDENTIALS` and mount the key file, or deploy to a platform with an attached service account. The sample media in the Video and Image tabs is loaded from public Cloud Storage URLs, so the browser also needs access to `storage.googleapis.com`.

## How generation works

`response_utils.get_gemini_response()` centralizes model calls:

1. Adds safety settings for harassment, hate speech, sexually explicit content, and dangerous content (`BLOCK_ONLY_HIGH`).
2. Calls `client.models.generate_content_stream()` with model `gemini-3.8-flash`.
3. Collects each streamed `chunk.text` into a list, tolerating empty chunks, and joins them into a single string.

Tab-specific `GenerateContentConfig` values control `temperature` and `max_output_tokens` (4096):

- Story tab: `temperature` 0.30 (Low) or 0.95 (High).
- Marketing tab: `temperature` 0.8.
- Video and Image playgrounds: `temperature` 0.1.

## Safety and logging

- **Safety:** All requests apply `BLOCK_ONLY_HIGH` thresholds across the four harm categories.
- **Logging:** A Cloud Logging handler is attached at startup; generated responses are also logged with `logging.info` in each tab.
