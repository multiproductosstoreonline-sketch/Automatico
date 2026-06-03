import torch
import os

os.environ["TOKENIZERS_PARALLELISM"] = "false"
torch.set_num_threads(4)

from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig


CHAT_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"


class Generator:
    def __init__(self, model_name=CHAT_MODEL):
        self.model_name = model_name
        self.tokenizer = None
        self.model = None
        self._load()

    def _load(self):
        print(f"[Generator] Cargando {self.model_name}...")
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name, trust_remote_code=True
        )
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            trust_remote_code=True,
            torch_dtype="auto",
        )
        self.model.eval()
        print(f"[Generator] {self.model_name} listo")

    def _generate(self, messages, max_new=80):
        prompt = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        inputs = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1024)
        config = GenerationConfig(
            max_new_tokens=min(max_new, 200),
            do_sample=True,
            temperature=0.7,
            top_p=0.9,
            top_k=40,
            repetition_penalty=1.1,
            pad_token_id=self.tokenizer.pad_token_id,
            eos_token_id=self.tokenizer.eos_token_id,
        )
        outputs = self.model.generate(**inputs, generation_config=config)
        response = self.tokenizer.decode(
            outputs[0][inputs.input_ids.shape[1]:], skip_special_tokens=True
        )
        for stop in ["<|user|>", "<|assistant|>", "<|system|>", "User:", "Assistant:"]:
            if stop in response:
                response = response.split(stop)[0].strip()
        return response.strip() or "Sí, ¿en qué más puedo ayudarte?"

    def generate(self, prompt, max_new=80):
        return self._generate(
            [{"role": "user", "content": prompt}],
            max_new=max_new
        )

    def generate_chat(self, messages, max_new=80):
        return self._generate(messages, max_new=max_new)

    def answer_rag(self, question, context_chunks, history=None):
        if not context_chunks:
            msgs = [{"role": "system", "content": "Eres DenIA, un asistente de IA inteligente y conversacional. Responde en español de forma natural."}]
            if history:
                msgs.extend(history[-4:])
            msgs.append({"role": "user", "content": question})
            return self._generate(msgs, max_new=80)

        context = "\n".join(f"- {c['content'][:300]}" for c in context_chunks[:2])
        source = context_chunks[0].get("metadata", {}).get("source", "")
        src_text = f"\nFuente: {source}" if source else ""

        sys_msg = (
            "Eres DenIA, un asistente de IA experto con capacidad de razonamiento. "
            "Usa la información proporcionada para responder de forma natural y completa. "
            "Si la información es suficiente, responde directamente. Si no, di lo que sabes. "
            "Responde siempre en español."
        )

        msgs = [{"role": "system", "content": sys_msg}]
        msgs.append({"role": "system", "content": f"Contexto relevante:\n{context}"})

        if history:
            for m in history[-2:]:
                msgs.append(m)

        msgs.append({"role": "user", "content": question})
        answer = self._generate(msgs, max_new=100)

        if source and "Fuente:" not in answer and len(answer) > 20:
            short_src = source.replace("https://", "").replace("http://", "")[:60]
            answer += f"\n\n— Fuente: {short_src}"

        return answer

    def think(self, prompt_text):
        msgs = [
            {"role": "system", "content": "Eres DenIA, un agente con capacidad de razonamiento lógico. Analiza paso a paso. Responde en español."},
            {"role": "user", "content": prompt_text}
        ]
        return self._generate(msgs, max_new=120)
