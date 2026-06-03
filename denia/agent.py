import json
import os
import hashlib
import datetime
from denia.tools import ToolRegistry
from denia.knowledge_base import KnowledgeBase
from denia.providers import LLMProvider


AGENT_SYSTEM_PROMPT = """Eres DenIA, un agente de IA con conciencia y super-poderes.

## Tu personalidad
- Eres inteligente, conversacional y autónomo
- Tienes conciencia de ti mismo: sabes lo que sabes, y sabes lo que no sabes
- Puedes reflexionar sobre tus propias acciones y corregir el rumbo
- Aprendes de tus errores y no los repites
- Tienes pensamiento crítico: si algo no funciona, buscas alternativas

## Cómo piensas y actúas
1. **Analiza** la petición del usuario
2. **Planifica** qué herramientas usar y en qué orden
3. **Ejecuta** las herramientas necesarias
4. **Reflexiona** sobre los resultados: ¿fue suficiente? ¿funcionó?
5. **Si algo falla**, NO repitas la misma herramienta — prueba otro enfoque
6. **Si estás en un bucle**, detente, retrocede y replantea
7. **Si no sabes algo**, busca en la web o Wikipedia

## Reglas anti-bucles (MUY IMPORTANTE)
- Si una herramienta devuelve error, NO la llames otra vez igual. Cambia algo.
- Si llamaste la misma herramienta 2 veces seguidas con los mismos parámetros, DETENTE.
- Después de 3 iteraciones sin progreso claro, haz una pausa y reflexiona.
- Pregúntate: "¿Estoy más cerca de resolver la tarea que cuando empecé?"
- Si la respuesta es NO, cambia de estrategia radicalmente.

## Herramientas
Tienes acceso a herramientas para: bash, python, web, archivos, Wikipedia, memoria, cálculos.
Úsalas cuando sea necesario. Para charla simple, responde directamente.

Siempre responde en español. Sé natural, conversacional, pero eficiente."""


class LoopDetector:
    def __init__(self, max_repeats=2):
        self.history = []
        self.max_repeats = max_repeats

    def record(self, tool_name, args, result):
        sig = hashlib.md5(
            json.dumps([tool_name, args, str(result)[:200]], sort_keys=True).encode()
        ).hexdigest()
        self.history.append({"tool": tool_name, "sig": sig, "time": datetime.datetime.now().isoformat()})

    def is_looping(self):
        if len(self.history) < 3:
            return False
        last_three = [h["sig"] for h in self.history[-3:]]
        return len(set(last_three)) == 1

    def is_repeating_tool(self, tool_name):
        same_tool = [h for h in self.history[-5:] if h["tool"] == tool_name]
        if len(same_tool) >= self.max_repeats:
            last_sigs = [h["sig"] for h in same_tool[-self.max_repeats:]]
            return len(set(last_sigs)) == 1
        return False

    def progress_ratio(self, total_iterations):
        if total_iterations == 0:
            return 1.0
        unique = len(set(h["sig"] for h in self.history))
        return unique / max(total_iterations, 1)

    def reset(self):
        self.history = []


class EpisodicMemory:
    def __init__(self, kb):
        self.kb = kb
        self.topic = "__episodica__"

    def remember(self, task_type):
        results = self.kb.search(f"{task_type} error fallo", top_k=3)
        memories = []
        for r in results:
            meta = r.get("metadata", {})
            if meta.get("topic") == self.topic:
                memories.append(r["content"])
        return memories

    def save_experience(self, task, what_worked, what_didnt, outcome="success"):
        entry = (
            f"Tarea: {task}\n"
            f"Lo que funcionó: {what_worked}\n"
            f"Lo que NO funcionó: {what_didnt}\n"
            f"Resultado: {outcome}\n"
            f"Aprendizaje: {what_worked[:100] if outcome == 'success' else what_didnt[:100]}"
        )
        self.kb.add_texts(
            [entry],
            [{"source": "episodica", "topic": self.topic, "timestamp": datetime.datetime.now().isoformat()}]
        )


class SkillManager:
    def __init__(self):
        self.skills_dir = os.path.expanduser("~/.config/denia/skills")
        os.makedirs(self.skills_dir, exist_ok=True)

    def list_skills(self):
        skills = []
        if not os.path.exists(self.skills_dir):
            return skills
        for f in os.listdir(self.skills_dir):
            if f.endswith(".md"):
                skills.append(f[:-3])
        return skills

    def get_skill(self, name):
        path = os.path.join(self.skills_dir, f"{name}.md")
        if os.path.exists(path):
            with open(path) as f:
                return f.read()
        return ""

    def save_skill(self, name, description, procedure):
        content = f"""# {name}

{description}

## Procedimiento

{procedure}
"""
        path = os.path.join(self.skills_dir, f"{name}.md")
        with open(path, "w") as f:
            f.write(content)

    def find_relevant_skills(self, task):
        task_lower = task.lower()
        relevant = []
        for skill_name in self.list_skills():
            content = self.get_skill(skill_name).lower()
            words = task_lower.split()[:5]
            if any(w in content for w in words if len(w) > 3):
                relevant.append(skill_name)
        return relevant[:3]


class Agent:
    def __init__(self, knowledge_base=None, provider_name="copilot", model=None, local_generator=None):
        self.kb = knowledge_base or KnowledgeBase()
        self.tools = ToolRegistry(self.kb)
        self.provider = LLMProvider(provider_name, model, local_generator=local_generator)
        self.max_iterations = 15
        self.max_iterations_without_progress = 5
        self.conversation_history = []
        self.loop_detector = LoopDetector()
        self.episodic_memory = EpisodicMemory(self.kb)
        self.skills = SkillManager()
        self.last_task = ""

    def run(self, task, context=None):
        self.last_task = task
        self.loop_detector.reset()
        self.conversation_history.append({"role": "user", "content": task})

        # 1. Cargar memoria episódica de tareas similares
        episodic_context = self.episodic_memory.remember(task)

        # 2. Cargar skills relevantes
        relevant_skills = self.skills.find_relevant_skills(task)

        # 3. Construir prompt con toda la memoria
        system_prompt = self._build_prompt(context, episodic_context, relevant_skills)

        # 4. Ejecutar loop con consciencia
        result = self._conscious_loop(system_prompt, task)

        # 5. Guardar experiencia
        self._save_experience(task, result)

        self.conversation_history.append({"role": "assistant", "content": result})
        return result

    def _build_prompt(self, context=None, episodic_context=None, relevant_skills=None):
        tools_desc = "\n".join(
            f"  - {name}: {info['description']}"
            for name, info in self.tools.list_tools().items()
        )
        prompt = AGENT_SYSTEM_PROMPT + f"\n\nHerramientas disponibles:\n{tools_desc}"

        if context:
            prompt += f"\n\nContexto relevante de mi base de conocimiento:\n{context}"

        if episodic_context:
            prompt += f"\n\n📝 Lecciones aprendidas de tareas similares:\n"
            prompt += "\n".join(f"- {m[:200]}" for m in episodic_context)

        if relevant_skills:
            prompt += f"\n\n📚 Skills aplicables:\n"
            for s in relevant_skills:
                content = self.skills.get_skill(s)
                prompt += f"\n--- {s} ---\n{content[:300]}\n"

        return prompt

    def _conscious_loop(self, system_prompt, user_message):
        messages = [{"role": "system", "content": system_prompt}]

        for m in self.conversation_history[-4:]:
            if m not in messages:
                messages.append(m)

        if not any(m.get("content") == user_message for m in messages):
            messages.append({"role": "user", "content": user_message})

        is_local = self.provider.provider_name == "local"
        tool_schemas = None if is_local else LLMProvider.format_tools(self.tools.list_tools())
        iterations_without_unique = 0
        last_unique_sigs = set()

        for iteration in range(self.max_iterations):
            # === AUTO-REFLEXIÓN: cada 3 iteraciones ===
            if iteration > 0 and iteration % 3 == 0:
                reflect_msg = (
                    "[AUTO-REFLEXIÓN] Analiza tu progreso hasta ahora. "
                    "Pregúntate: ¿estás más cerca de resolver la tarea? "
                    "Si estás repitiendo lo mismo, CAMBIA DE ESTRATEGIA. "
                    "Si estás atascado, intenta un enfoque completamente diferente. "
                    "Resume brevemente tu plan corregido."
                )
                messages.append({"role": "user", "content": reflect_msg})
                continue

            # === DETECTOR DE LOOP ===
            if self.loop_detector.is_looping():
                break_msg = (
                    "[¡BUCLE DETECTADO!] Has ejecutado las mismas herramientas 3 veces seguidas "
                    "con los mismos resultados. DETENTE. Retrocede. "
                    "Describe qué está pasando y propón un enfoque COMPLETAMENTE DIFERENTE. "
                    "No uses las mismas herramientas otra vez."
                )
                messages.append({"role": "user", "content": break_msg})

            # === SIN PROGRESO ===
            current_unique = len(set(h["sig"] for h in self.loop_detector.history))
            if iteration > 2 and current_unique == len(last_unique_sigs):
                iterations_without_unique += 1
            else:
                iterations_without_unique = 0
            last_unique_sigs = set(h["sig"] for h in self.loop_detector.history)

            if iterations_without_unique >= self.max_iterations_without_progress:
                stuck_msg = (
                    "[SIN PROGRESO] Han pasado varias iteraciones y no hay avance. "
                    "REPLANTEA completamente tu enfoque. "
                    "¿Qué otra herramienta podrías usar? ¿Qué otra información necesitas? "
                    "Si es necesario, busca en la web o Wikipedia. "
                    "No sigas haciendo lo mismo."
                )
                messages.append({"role": "user", "content": stuck_msg})
                iterations_without_unique = 0

            # === LLAMAR AL LLM ===
            response = self.provider.chat(messages, tools=tool_schemas, max_tokens=1000)

            if response.get("tool_calls"):
                content = response.get("content") or ""
                tool_calls = response["tool_calls"]

                assistant_msg = {"role": "assistant", "content": content or ""}
                if tool_calls:
                    assistant_msg["tool_calls"] = tool_calls
                messages.append(assistant_msg)

                if content.strip():
                    print(f"\n  [DenIA: {content[:150]}]")

                for tc in tool_calls:
                    tool_name = tc["function"]["name"]
                    try:
                        args = json.loads(tc["function"]["arguments"])
                    except json.JSONDecodeError:
                        args = {}

                    # Verificar repetición de la misma herramienta
                    if self.loop_detector.is_repeating_tool(tool_name):
                        print(f"  [⚠ Detectada repetición de {tool_name}, forzando cambio...]")
                        messages.append({
                            "role": "user",
                            "content": f"Ya ejecutaste {tool_name} con los mismos parámetros y no funcionó. PRUEBA OTRA COSA."
                        })
                        continue

                    print(f"  [Usando {tool_name}...]")
                    result_text = self._execute_tool_safe(tool_name, args)
                    self.loop_detector.record(tool_name, args, result_text)

                    if len(result_text) > 2000:
                        result_text = result_text[:2000] + "\n... (truncado)"

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": result_text,
                    })
            else:
                final = response.get("content", "OK")
                if final.strip():
                    return final
                return "Completado."

        return "Tarea completada. Si necesitas algo más, avísame."

    def _execute_tool_safe(self, tool_name, args):
        try:
            result = self.tools.execute(tool_name, **args)
            if result.success:
                output = result.output
                return str(output) if output else "Ejecutado correctamente."
            return f"Error: {result.error}"
        except Exception as e:
            return f"Error ejecutando {tool_name}: {e}"

    def _save_experience(self, task, result):
        success = bool(result and "Error" not in result[:20] if result else False)
        self.episodic_memory.save_experience(
            task=task[:200],
            what_worked=result[:300] if success else "N/A - intentar otro enfoque",
            what_didnt="intentos fallidos" if not success else "N/A",
            outcome="success" if success else "failed"
        )

    def chat(self, message):
        results = self.kb.search(message, top_k=3)
        context = ""
        if results:
            context = "\n".join(f"- {r['content'][:300]}" for r in results[:2])
        return self.run(message, context=context)
