import google.generativeai as genai

genai.configure(api_key="AIzaSyCDi6OLMJcaDuXXy_s4nogLIHXTa-kpdC0")

for model in genai.list_models():
    print(model.name)