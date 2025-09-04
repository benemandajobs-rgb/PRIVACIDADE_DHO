#!/usr/bin/env python3
"""
PDF para Flipbook - Gerador de Flipbook Interativo Simplificado
Versão que não requer Poppler
"""

import os
import base64
import argparse
from pathlib import Path
from PIL import Image
import io

try:
    import fitz  # PyMuPDF
except ImportError:
    print("Instalando PyMuPDF...")
    import subprocess
    subprocess.check_call(["pip", "install", "PyMuPDF"])
    import fitz

class FlipbookGenerator:
    def __init__(self, output_dir="output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
    def convert_pdf_to_images(self, pdf_path, quality=150):
        """Converte PDF em imagens usando PyMuPDF em vez de pdf2image+poppler"""
        print(f"Convertendo PDF: {pdf_path}")
        
        # Abrir o documento PDF com PyMuPDF
        doc = fitz.open(pdf_path)
        image_paths = []
        
        # Converter cada página para imagem
        for i, page in enumerate(doc):
            # Renderizar página como imagem
            pix = page.get_pixmap(matrix=fitz.Matrix(quality/72, quality/72))
            img_path = self.output_dir / f"page_{i+1:03d}.jpg"
            
            # Converter para PIL Image e salvar
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            img.save(str(img_path), 'JPEG', quality=95)
            
            image_paths.append(str(img_path))
            print(f"Página {i+1} salva: {img_path}")
            
        return image_paths
    
    def create_flipbook_html(self, title, image_paths):
        """Cria HTML do flipbook"""
        pages_data = []
        for img_path in image_paths:
            with open(img_path, 'rb') as img_file:
                img_data = base64.b64encode(img_file.read()).decode()
                pages_data.append(f"data:image/jpeg;base64,{img_data}")
        
        html_content = f"""
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} - Flipbook</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Arial', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }}
        
        .flipbook-container {{
            width: 100%;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }}
        
        .book-viewer {{
            position: relative;
            width: 100%;
            height: 80vh;
            background: #fff;
            border-radius: 15px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        
        .book {{
            position: relative;
            width: 100%;
            height: 100%;
            perspective: 1500px;
            transform-style: preserve-3d;
        }}
        
        .page-spread {{
            position: absolute;
            width: 100%;
            height: 100%;
            display: flex;
            transform-style: preserve-3d;
            transition: transform 0.8s ease-in-out;
        }}
        
        .page {{
            position: absolute;
            width: 50%;
            height: 100%;
            background: #fff;
            border: 1px solid #e0e0e0;
            transform-origin: left center;
            backface-visibility: hidden;
            overflow: hidden;
            cursor: pointer;
        }}
        
        .page-left {{
            left: 0;
            border-right: 1px solid #e0e0e0;
        }}
        
        .page-right {{
            right: 0;
            border-left: 1px solid #e0e0e0;
            transform-origin: right center;
        }}
        
        .page img {{
            width: 100%;
            height: 100%;
            object-fit: contain;
            user-select: none;
        }}
        
        .controls {{
            position: absolute;
            bottom: 20px;
            left: 50%;
            transform: translateX(-50%);
            display: flex;
            gap: 15px;
            z-index: 1000;
        }}
        
        .nav-btn {{
            background: rgba(0,0,0,0.7);
            color: white;
            border: none;
            padding: 12px 20px;
            border-radius: 25px;
            cursor: pointer;
            font-size: 16px;
            transition: all 0.3s ease;
        }}
        
        .nav-btn:hover {{
            background: rgba(0,0,0,0.9);
            transform: translateY(-2px);
        }}
        
        .nav-btn:disabled {{
            background: rgba(0,0,0,0.3);
            cursor: not-allowed;
            transform: none;
        }}
        
        .page-info {{
            background: rgba(0,0,0,0.7);
            color: white;
            padding: 10px 20px;
            border-radius: 20px;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        
        .zoom-controls {{
            position: absolute;
            top: 20px;
            right: 20px;
            display: flex;
            gap: 10px;
            z-index: 1000;
        }}
        
        .zoom-btn, .fullscreen-btn {{
            background: rgba(0,0,0,0.7);
            color: white;
            border: none;
            padding: 10px 15px;
            border-radius: 50%;
            cursor: pointer;
            font-size: 18px;
            transition: all 0.3s ease;
        }}
        
        .zoom-btn:hover, .fullscreen-btn:hover {{
            background: rgba(0,0,0,0.9);
            transform: scale(1.1);
        }}
        
        .book-container {{
            position: relative;
            width: 100%;
            height: 100%;
            overflow: hidden;
        }}
        
        @media (max-width: 768px) {{
            .book-viewer {{
                height: 60vh;
            }}
            
            .controls {{
                bottom: 10px;
                gap: 10px;
            }}
            
            .nav-btn {{
                padding: 10px 15px;
                font-size: 14px;
            }}
        }}
    </style>
</head>
<body>
    <div class="flipbook-container">
        <div class="book-viewer">
            <div class="book-container">
                <div class="book" id="book">
                    <!-- Páginas serão inseridas aqui -->
                </div>
            </div>
            
            <div class="zoom-controls">
                <button class="zoom-btn" onclick="zoomIn()" title="Zoom In">+</button>
                <button class="zoom-btn" onclick="zoomOut()" title="Zoom Out">-</button>
                <button class="fullscreen-btn" onclick="toggleFullscreen()" title="Tela Cheia">⛶</button>
            </div>
            
            <div class="controls">
                <button class="nav-btn" id="prevBtn" onclick="previousPage()">Anterior</button>
                <div class="page-info">
                    <span id="currentPage">1</span> / <span id="totalPages">{len(pages_data)}</span>
                </div>
                <button class="nav-btn" id="nextBtn" onclick="nextPage()">Próximo</button>
            </div>
        </div>
    </div>

    <script>
        const pages = {pages_data};
        let currentPageIndex = 0;
        let zoomLevel = 1;
        let isFullscreen = false;
        
        function initializeBook() {{
            const book = document.getElementById('book');
            book.innerHTML = '';
            
            for (let i = 0; i < pages.length; i++) {{
                const pageSpread = document.createElement('div');
                pageSpread.className = 'page-spread';
                pageSpread.style.transform = `translateX(${{100 * (i - currentPageIndex)}}%)`;
                
                const leftPage = document.createElement('div');
                leftPage.className = 'page page-left';
                
                const rightPage = document.createElement('div');
                rightPage.className = 'page page-right';
                
                if (i < pages.length) {{
                    const leftImg = document.createElement('img');
                    leftImg.src = pages[i];
                    leftPage.appendChild(leftImg);
                }}
                
                if (i + 1 < pages.length) {{
                    const rightImg = document.createElement('img');
                    rightImg.src = pages[i + 1];
                    rightPage.appendChild(rightImg);
                }}
                
                pageSpread.appendChild(leftPage);
                pageSpread.appendChild(rightPage);
                book.appendChild(pageSpread);
            }}
            
            updatePageInfo();
            updateButtons();
        }}
        
        function nextPage() {{
            if (currentPageIndex < pages.length - 2) {{
                currentPageIndex += 2;
                updateBook();
            }}
        }}
        
        function previousPage() {{
            if (currentPageIndex > 0) {{
                currentPageIndex -= 2;
                updateBook();
            }}
        }}
        
        function updateBook() {{
            const book = document.getElementById('book');
            const pageSpreads = book.querySelectorAll('.page-spread');
            
            pageSpreads.forEach((spread, index) => {{
                spread.style.transform = `translateX(${{100 * (index - Math.floor(currentPageIndex / 2))}}%)`;
            }});
            
            updatePageInfo();
            updateButtons();
        }}
        
        function updatePageInfo() {{
            document.getElementById('currentPage').textContent = currentPageIndex + 1;
            document.getElementById('totalPages').textContent = pages.length;
        }}
        
        function updateButtons() {{
            document.getElementById('prevBtn').disabled = currentPageIndex <= 0;
            document.getElementById('nextBtn').disabled = currentPageIndex >= pages.length - 2;
        }}
        
        function zoomIn() {{
            zoomLevel = Math.min(zoomLevel + 0.2, 3);
            applyZoom();
        }}
        
        function zoomOut() {{
            zoomLevel = Math.max(zoomLevel - 0.2, 0.5);
            applyZoom();
        }}
        
        function applyZoom() {{
            const book = document.querySelector('.book-container');
            book.style.transform = `scale(${{zoomLevel}})`;
        }}
        
        function toggleFullscreen() {{
            const viewer = document.querySelector('.book-viewer');
            
            if (!isFullscreen) {{
                if (viewer.requestFullscreen) {{
                    viewer.requestFullscreen();
                }} else if (viewer.webkitRequestFullscreen) {{
                    viewer.webkitRequestFullscreen();
                }} else if (viewer.msRequestFullscreen) {{
                    viewer.msRequestFullscreen();
                }}
            }} else {{
                if (document.exitFullscreen) {{
                    document.exitFullscreen();
                }} else if (document.webkitExitFullscreen) {{
                    document.webkitExitFullscreen();
                }} else if (document.msExitFullscreen) {{
                    document.msExitFullscreen();
                }}
            }}
            
            isFullscreen = !isFullscreen;
        }}
        
        // Controles de teclado
        document.addEventListener('keydown', (e) => {{
            switch(e.key) {{
                case 'ArrowLeft':
                    previousPage();
                    break;
                case 'ArrowRight':
                    nextPage();
                    break;
                case '+':
                case '=':
                    zoomIn();
                    break;
                case '-':
                case '_':
                    zoomOut();
                    break;
                case 'f':
                case 'F':
                    toggleFullscreen();
                    break;
            }}
        }});
        
        // Inicializar
        document.addEventListener('DOMContentLoaded', () => {{
            initializeBook();
            
            // Adicionar animação de entrada suave
            const container = document.querySelector('.book-viewer');
            container.style.opacity = '0';
            container.style.transform = 'scale(0.9)';
            
            setTimeout(() => {{
                container.style.transition = 'all 0.8s ease';
                container.style.opacity = '1';
                container.style.transform = 'scale(1)';
            }}, 100);
        }});
    </script>
</body>
</html>
"""
        
        html_file = self.output_dir / "index.html"
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
            
        return str(html_file)

def main():
    parser = argparse.ArgumentParser(description='PDF para Flipbook')
    parser.add_argument('pdf_path', help='Caminho do arquivo PDF')
    parser.add_argument('--title', default='Meu Flipbook', help='Título do flipbook')
    parser.add_argument('--quality', type=int, default=150, help='Qualidade das imagens (DPI)')
    parser.add_argument('--output', default='output', help='Diretório de saída')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.pdf_path):
        print(f"Erro: Arquivo PDF não encontrado: {args.pdf_path}")
        return
    
    generator = FlipbookGenerator(args.output)
    
    print("🚀 Iniciando conversão de PDF para Flipbook...")
    
    # Converter PDF para imagens
    image_paths = generator.convert_pdf_to_images(args.pdf_path, args.quality)
    
    # Criar HTML do flipbook
    html_path = generator.create_flipbook_html(args.title, image_paths)
    
    print(f"✅ Flipbook criado com sucesso!")
    print(f"📁 Arquivos salvos em: {os.path.abspath(args.output)}")
    print(f"🌐 Abra o arquivo: {html_path}")
    
    # Abrir no navegador (opcional)
    import webbrowser
    webbrowser.open(f'file://{os.path.abspath(html_path)}')

if __name__ == "__main__":
    main()