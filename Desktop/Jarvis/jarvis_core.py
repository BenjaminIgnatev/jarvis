"""
J.A.R.V.I.S. Core — Ollama local LLM integration with tool calling.
"""

import json
from openai import OpenAI
import system_tools
from config import OLLAMA_BASE_URL, OLLAMA_MODEL, SYSTEM_PROMPT


# ─── Tool definitions (Anthropic schema format, converted to OpenAI below) ────

_TOOLS_RAW = [
    {
        "name": "open_application",
        "description": "Открыть приложение или программу на компьютере. Примеры: браузер, блокнот, калькулятор, spotify, discord, vs code.",
        "input_schema": {
            "type": "object",
            "properties": {
                "app_name": {"type": "string", "description": "Название приложения на русском или английском"}
            },
            "required": ["app_name"]
        }
    },
    {
        "name": "close_application",
        "description": "Закрыть приложение по имени процесса.",
        "input_schema": {
            "type": "object",
            "properties": {
                "app_name": {"type": "string", "description": "Имя процесса (без .exe)"}
            },
            "required": ["app_name"]
        }
    },
    {
        "name": "search_web",
        "description": "Поиск в интернете через браузер.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Поисковый запрос"},
                "engine": {"type": "string", "description": "Поисковик: google, yandex, youtube, wikipedia"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "open_url",
        "description": "Открыть конкретный сайт или URL в браузере.",
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL или домен сайта"}
            },
            "required": ["url"]
        }
    },
    {
        "name": "get_system_info",
        "description": "Получить текущую информацию о системе: CPU, RAM, диск, батарея, время, дата.",
        "input_schema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "get_running_processes",
        "description": "Список запущенных процессов, отсортированных по использованию CPU.",
        "input_schema": {
            "type": "object",
            "properties": {
                "top_n": {"type": "integer", "description": "Сколько процессов показать (по умолчанию 15)"}
            }
        }
    },
    {
        "name": "kill_process",
        "description": "Принудительно завершить процесс по имени.",
        "input_schema": {
            "type": "object",
            "properties": {
                "process_name": {"type": "string", "description": "Имя процесса"}
            },
            "required": ["process_name"]
        }
    },
    {
        "name": "run_shell_command",
        "description": "Выполнить произвольную команду PowerShell и получить вывод. Используй с осторожностью.",
        "input_schema": {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "PowerShell команда для выполнения"}
            },
            "required": ["command"]
        }
    },
    {
        "name": "take_screenshot",
        "description": "Сделать скриншот всего экрана и сохранить на рабочий стол.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filename": {"type": "string", "description": "Имя файла (опционально)"}
            }
        }
    },
    {
        "name": "list_files",
        "description": "Показать файлы и папки в указанной директории. Можно использовать: desktop, documents, downloads, или полный путь.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Путь к папке (desktop, documents, downloads, или полный путь)"}
            }
        }
    },
    {
        "name": "open_file",
        "description": "Открыть файл или папку стандартным приложением.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Полный путь к файлу или папке"}
            },
            "required": ["path"]
        }
    },
    {
        "name": "create_file",
        "description": "Создать текстовый файл с заданным содержимым.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Путь для создания файла"},
                "content": {"type": "string", "description": "Содержимое файла"}
            },
            "required": ["path"]
        }
    },
    {
        "name": "read_file",
        "description": "Прочитать и вернуть содержимое текстового файла.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Путь к файлу"}
            },
            "required": ["path"]
        }
    },
    {
        "name": "set_volume",
        "description": "Установить громкость системы от 0 до 100.",
        "input_schema": {
            "type": "object",
            "properties": {
                "level": {"type": "integer", "description": "Уровень громкости от 0 до 100"}
            },
            "required": ["level"]
        }
    },
    {
        "name": "mute_volume",
        "description": "Заглушить или включить звук системы.",
        "input_schema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "get_weather",
        "description": "Получить текущую погоду в указанном городе.",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "Название города (по умолчанию Москва)"}
            }
        }
    },
    {
        "name": "create_reminder",
        "description": "Создать напоминание, которое появится через указанное количество минут.",
        "input_schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Текст напоминания"},
                "minutes": {"type": "integer", "description": "Через сколько минут показать"}
            },
            "required": ["text", "minutes"]
        }
    },
    {
        "name": "type_text",
        "description": "Напечатать текст с клавиатуры в текущем активном окне.",
        "input_schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Текст для ввода"}
            },
            "required": ["text"]
        }
    },
    {
        "name": "press_key",
        "description": "Нажать клавишу или комбинацию клавиш. Примеры: enter, escape, ctrl+c, ctrl+v, alt+tab, win+d.",
        "input_schema": {
            "type": "object",
            "properties": {
                "key": {"type": "string", "description": "Клавиша или комбинация через +"}
            },
            "required": ["key"]
        }
    },
    {
        "name": "get_clipboard",
        "description": "Прочитать текущее содержимое буфера обмена.",
        "input_schema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "set_clipboard",
        "description": "Скопировать текст в буфер обмена.",
        "input_schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Текст для копирования"}
            },
            "required": ["text"]
        }
    },
    {
        "name": "shutdown_computer",
        "description": "Выключить компьютер через указанное количество секунд.",
        "input_schema": {
            "type": "object",
            "properties": {
                "delay_seconds": {"type": "integer", "description": "Задержка в секундах (по умолчанию 30)"}
            }
        }
    },
    {
        "name": "restart_computer",
        "description": "Перезагрузить компьютер через указанное количество секунд.",
        "input_schema": {
            "type": "object",
            "properties": {
                "delay_seconds": {"type": "integer", "description": "Задержка в секундах (по умолчанию 30)"}
            }
        }
    },
    {
        "name": "cancel_shutdown",
        "description": "Отменить запланированное выключение или перезагрузку.",
        "input_schema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "lock_computer",
        "description": "Заблокировать экран компьютера.",
        "input_schema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "get_screen_size",
        "description": "Получить разрешение экрана в пикселях.",
        "input_schema": {
            "type": "object",
            "properties": {}
        }
    },
]

# Convert Anthropic schema format → OpenAI function calling format
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": t["name"],
            "description": t["description"],
            "parameters": t.get("input_schema", {"type": "object", "properties": {}}),
        }
    }
    for t in _TOOLS_RAW
]

# Map tool names to functions
TOOL_MAP = {
    "open_application":   system_tools.open_application,
    "close_application":  system_tools.close_application,
    "search_web":         system_tools.search_web,
    "open_url":           system_tools.open_url,
    "get_system_info":    system_tools.get_system_info,
    "get_running_processes": system_tools.get_running_processes,
    "kill_process":       system_tools.kill_process,
    "run_shell_command":  system_tools.run_shell_command,
    "take_screenshot":    system_tools.take_screenshot,
    "list_files":         system_tools.list_files,
    "open_file":          system_tools.open_file,
    "create_file":        system_tools.create_file,
    "read_file":          system_tools.read_file,
    "set_volume":         system_tools.set_volume,
    "mute_volume":        system_tools.mute_volume,
    "get_weather":        system_tools.get_weather,
    "create_reminder":    system_tools.create_reminder,
    "type_text":          system_tools.type_text,
    "press_key":          system_tools.press_key,
    "get_clipboard":      system_tools.get_clipboard,
    "set_clipboard":      system_tools.set_clipboard,
    "shutdown_computer":  system_tools.shutdown_computer,
    "restart_computer":   system_tools.restart_computer,
    "cancel_shutdown":    system_tools.cancel_shutdown,
    "lock_computer":      system_tools.lock_computer,
    "get_screen_size":    system_tools.get_screen_size,
}


class JarvisCore:
    def __init__(self, on_status=None, on_tool_use=None):
        self.client = OpenAI(
            base_url=OLLAMA_BASE_URL,
            api_key="ollama",  # required by openai library, unused by Ollama
        )
        self.model = OLLAMA_MODEL
        self.history = []
        self.on_status = on_status or (lambda s: None)
        self.on_tool_use = on_tool_use or (lambda n, r: None)

    def process(self, user_input: str) -> str:
        """Process a command. Returns Jarvis's text response."""
        self.history.append({"role": "user", "content": user_input})
        self.on_status("thinking")

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": SYSTEM_PROMPT}] + self.history,
                tools=TOOLS,
            )

            # Tool use loop
            while response.choices[0].finish_reason == "tool_calls":
                msg = response.choices[0].message

                # Add assistant message with tool calls to history
                self.history.append({
                    "role": "assistant",
                    "content": msg.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            }
                        }
                        for tc in (msg.tool_calls or [])
                    ]
                })

                # Execute each tool and append results
                for tc in (msg.tool_calls or []):
                    fn = TOOL_MAP.get(tc.function.name)
                    self.on_status(f"tool:{tc.function.name}")
                    try:
                        args = json.loads(tc.function.arguments)
                        result = fn(**args) if fn else f"Tool '{tc.function.name}' not found."
                        if isinstance(result, dict):
                            result = json.dumps(result, ensure_ascii=False, indent=2)
                    except Exception as e:
                        result = f"Tool error: {e}"

                    self.on_tool_use(tc.function.name, str(result))
                    self.history.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": str(result),
                    })

                self.on_status("thinking")
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "system", "content": SYSTEM_PROMPT}] + self.history,
                    tools=TOOLS,
                )

            # Extract final text
            final_text = response.choices[0].message.content or "Done, sir."
            self.history.append({"role": "assistant", "content": final_text})

            # Trim history to last 30 messages
            if len(self.history) > 30:
                self.history = self.history[-30:]

            return final_text

        except Exception as e:
            return f"System error: {str(e)}"

    def reset_history(self):
        """Clear conversation history."""
        self.history = []
