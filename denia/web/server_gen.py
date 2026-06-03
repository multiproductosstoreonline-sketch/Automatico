import os
import re
import sys
import asyncio
from concurrent.futures import ThreadPoolExecutor
from transformers import pipeline, set_seed, GenerationConfig

_project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

os.environ["TOKENIZERS_PARALLELISM"] = "false"


class ServerGenerator:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.executor = ThreadPoolExecutor(max_workers=1)

        model_name = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
        fallback = "distilgpt2"
        self.model_name = model_name

        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer

            print(f"[ServerGenerator] Cargando {model_name}...")
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.tokenizer.pad_token = self.tokenizer.eos_token

            self.model = AutoModelForCausalLM.from_pretrained(
                model_name,
                torch_dtype="auto",
                low_cpu_mem_usage=True,
            )
            self.chat_template = getattr(self.tokenizer, "apply_chat_template", None)
            params = self.model.num_parameters() / 1e6
            print(f"[ServerGenerator] {model_name} listo ({params:.0f}M params)")
        except Exception as e:
            print(f"[ServerGenerator] Error: {e}, usando fallback {fallback}")
            self.model_name = fallback
            self.pipe = pipeline("text-generation", model=fallback)
            self.tokenizer = None
            self.model = None
            self.chat_template = None

        set_seed(42)

    def _generate_config(self, max_new=120):
        return GenerationConfig(
            max_new_tokens=min(max_new, 256),
            do_sample=True,
            temperature=0.7,
            top_p=0.92,
            top_k=40,
            repetition_penalty=1.15,
            pad_token_id=self.tokenizer.eos_token_id if self.tokenizer else 50256,
            eos_token_id=self.tokenizer.eos_token_id if self.tokenizer else 50256,
        )

    def generate(self, prompt, max_new=120):
        if self.model is None:
            config = GenerationConfig(max_new_tokens=min(max_new, 256), do_sample=True, pad_token_id=50256)
            result = self.pipe(prompt, generation_config=config)
            return result[0]["generated_text"][len(prompt):].strip()

        inputs = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1024)
        config = self._generate_config(max_new)
        outputs = self.model.generate(**inputs, generation_config=config)
        response = self.tokenizer.decode(outputs[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
        return response.strip()

    def generate_chat(self, messages, max_new=100):
        if self.chat_template:
            prompt = self.chat_template(messages, tokenize=False, add_generation_prompt=True)
        else:
            prompt = "\n".join(f"{'U' if m['role']=='user' else 'D'}: {m['content']}" for m in messages[-4:]) + "\nD:"
        return self.generate(prompt, max_new)

    def answer_rag(self, question, context_chunks):
        if not context_chunks:
            return "No tengo información sobre eso. Puedes enseñarme en la sección Aprender."

        best = context_chunks[0]
        content = best["content"][:500]
        source = best.get("metadata", {}).get("source", "")

        sentences = content.split(". ")
        if len(sentences) > 1 and len(sentences[0]) < 20:
            content = ". ".join(sentences[1:])

        result = content.rstrip(".,;: ")
        if source:
            display = source.replace("https://", "").replace("http://", "")[:60]
            result += f"\n\n[Fuente: {display}]"

        return result

    def think(self, prompt_text, max_new=150):
        if self.chat_template:
            messages = [
                {"role": "system", "content": "Eres DenIA, un asistente de IA experto."},
                {"role": "user", "content": prompt_text},
            ]
            prompt = self.chat_template(messages, tokenize=False, add_generation_prompt=True)
        else:
            prompt = f"Razonamiento:\n{prompt_text}\nConclusión:"
        return self.generate(prompt, max_new)

    async def generate_stream(self, prompt, max_new=120):
        if self.model is None:
            result = self.generate(prompt, max_new)
            yield result
            return

        inputs = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1024)
        config = self._generate_config(max_new)

        output_ids = self.model.generate(**inputs, generation_config=config)
        full_text = self.tokenizer.decode(output_ids[0], skip_special_tokens=True)
        new_text = full_text[len(self.tokenizer.decode(inputs["input_ids"][0], skip_special_tokens=True)):].strip()

        words = new_text.split(" ")
        for i in range(0, len(words), 3):
            yield " ".join(words[i:i+3]) + " "
            await asyncio.sleep(0.02)

    async def answer_rag_stream(self, question, context_chunks):
        if not context_chunks:
            yield "No tengo información sobre eso."
            return

        best = context_chunks[0]
        content = best["content"][:500]
        source = best.get("metadata", {}).get("source", "")
        display = source.replace("https://", "").replace("http://", "")[:60] if source else ""

        sentences = content.split(". ")
        if len(sentences) > 1 and len(sentences[0]) < 20:
            content = ". ".join(sentences[1:])

        for i in range(0, len(content), 50):
            yield content[i:i+50]
            await asyncio.sleep(0.01)

        if display:
            yield f"\n\n[Fuente: {display}]"
