from google import genai
from google.genai import types

def get_gemini_response(client: genai.Client,
                        prompt,
                        config: types.GenerateContentConfig):
    # Add safety settings to the configuration
    config.safety_settings=[
        types.SafetySetting(category='HARM_CATEGORY_HARASSMENT',threshold='BLOCK_ONLY_HIGH'),
        types.SafetySetting(category='HARM_CATEGORY_HATE_SPEECH',threshold='BLOCK_ONLY_HIGH'),
        types.SafetySetting(category='HARM_CATEGORY_SEXUALLY_EXPLICIT',threshold='BLOCK_ONLY_HIGH'),
        types.SafetySetting(category='HARM_CATEGORY_DANGEROUS_CONTENT',threshold='BLOCK_ONLY_HIGH')
    ]

    final_response = []
    # Generate content in a streaming format so that the model output is streamed back in chunks.
    for chunk in client.models.generate_content_stream(
        model="gemini-3.8-flash",
        contents=prompt,
        config=config
    ):
        try:
            final_response.append(chunk.text)
        except IndexError:
            final_response.append("")
            continue

    return " ".join(final_response)
