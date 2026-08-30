from langchain_ollama import OllamaLLM
from langchain_core.prompts import PromptTemplate

# Try llama3 first, fall back to phi3 if not available
try:
    llm = OllamaLLM(model="llama3", temperature=0.7)
    print("Using llama3 model")
except Exception as e:
    print(f"llama3 not available: {e}, falling back to phi3")
    llm = OllamaLLM(model="phi3", temperature=0.7)
    print("Using phi3 model")

def get_llm():
    return llm

def create_chain(prompt_template: str):
    prompt = PromptTemplate.from_template(prompt_template)
    chain  = prompt | llm
    return chain