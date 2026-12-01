# 语音转文字与 Groq 语音助手

这是一个包含两个标签页的 Gradio 应用。

- **Speech to Text**：用浏览器录音或上传音频，选择语言，再点 **Transcribe**。此功能使用 Google 语音识别，无需 Groq API 密钥。
- **Groq Voice Assistant**：点 **Start Speaking**，允许麦克风访问后用英语提问。也可以直接输入问题并点 **Send**。Groq 的 `openai/gpt-oss-20b` 生成文字回复，浏览器会朗读回复。点 **Replay Answer** 可以重播。

## 从 GitHub 部署到 Render

1. 新建 GitHub 仓库，把 `app.py`、`requirements.txt` 和本 `README.md` 放在仓库根目录。
2. 在 [Render Dashboard](https://dashboard.render.com/) 选择 **New → Web Service**，连接该 GitHub 仓库并选择要部署的分支。
3. 在服务设置中填写以下值。

   | 设置 | 值 |
   | --- | --- |
   | Language / Runtime | `Python 3` |
   | Root Directory | 留空（文件位于仓库根目录） |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `python app.py` |

4. 在 **Environment Variables** 添加以下变量。可从 [Groq Console](https://console.groq.com/keys) 创建 API 密钥。请勿把密钥写进代码或提交到 GitHub。

   | 变量 | 值 |
   | --- | --- |
   | `GROQ_API_KEY` | 你的 Groq API 密钥 |
   | `PYTHON_VERSION` | `3.12.16` |

   Render 会自动提供 `PORT`。应用读取该值并监听 `0.0.0.0`。Render 的 Python 环境已包含音频转码所需的 FFmpeg。参见 [Render Web Services](https://render.com/docs/web-services)、[Python 版本设置](https://render.com/docs/python-version)和 [Render 自带工具](https://render.com/docs/native-runtimes#tools-and-utilities)。

5. 点 **Deploy Web Service**。部署完成后，打开 Render 提供的 `https://…onrender.com` 地址，试录或上传一段短音频，再到语音助手标签页发送一个问题。

## 本地运行

使用 Python 3.12。若要上传需要转码的音频（例如 MP3），请先安装 [FFmpeg](https://ffmpeg.org/download.html)，并确认 `ffmpeg` 和 `ffprobe` 可在终端运行。也可以先用标准 PCM WAV 文件测试。Apple 芯片的 Mac 还需为 Google 转录安装 FLAC，例如运行 `brew install flac`。参见 [SpeechRecognition 安装说明](https://pypi.org/project/SpeechRecognition/#flac-for-some-systems)。

macOS / Linux：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export GROQ_API_KEY="替换为你的 Groq API 密钥"
python app.py
```

Windows PowerShell：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:GROQ_API_KEY = "替换为你的 Groq API 密钥"
.\.venv\Scripts\python.exe app.py
```

打开 `http://localhost:7860`。只测试语音转文字时，可以省略设置 `GROQ_API_KEY` 的一行。要检查 Python 语法，可运行 `python -m py_compile app.py`。

## 使用提示

- 用 HTTPS 部署地址或 `localhost` 打开网页，并允许麦克风访问。语音助手的语音识别设为新加坡英语（`en-SG`）。如果浏览器不支持语音识别，可以试用 Chrome 或直接输入文字。如果回复没有自动朗读，点 **Replay Answer**。
- 独立转录会把音频发送给 Google。语音助手由浏览器识别语音，并把识别后的问题文字发给 Groq。公开部署的访问者会共用该服务配置的 Groq API 配额。
