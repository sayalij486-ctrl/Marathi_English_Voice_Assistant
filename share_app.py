import webview

webview.create_window(
    "SAYUDA AI - Personal Assistant",
    "https://marathienglishvoiceassistant-ahggrzwpkuanazvzq4dgys.streamlit.app/",
    width=1200,
    height=800,
    min_size=(900, 600),
    background_color="#0B0B0B"
)

webview.start()