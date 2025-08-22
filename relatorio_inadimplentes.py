import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import pandas as pd
from fpdf import FPDF
from datetime import datetime
import matplotlib.pyplot as plt
import os
import math

COLUNAS_DESEJADAS = ["cliente", "cpf", "contato", "email", "loja",
    "marca_do_veiculo", "ano_do_modelo", "data_vencimento", "valor_parcela", "dias_inadimplente"]

LOGO_PATH = r"D:\#docs\dev_studies\py_scripts\relatorio_inadimplentes\logo_altis.ico"

#PDF Personalizado
class PDFRelatorio(FPDF):
    def __init__(self):
        super().__init__()
        self.first_page = True
        self.set_auto_page_break(auto=True, margin=15)

    def header(self):
        if self.first_page:
            #Logo
            try:
                self.image(LOGO_PATH, 10, 8, 35)
            except:
                pass
            #Título
            self.set_font("Helvetica", "B", 16)
            self.set_text_color(0, 0, 70)
            self.cell(0, 10, "RELATÓRIO DE INADIMPLENTES", ln=True, align="C")
            self.set_font("Helvetica", "", 10)
            self.set_text_color(0, 0, 0)
            self.cell(0, 8, datetime.today().strftime("Data: %d/%m/%Y"), ln=True, align="R")
            self.ln(5)
            self.first_page = False

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 10, f"Página {self.page_no()}", align="C")
        #Borda da página
        self.set_draw_color(0, 0, 70)
        self.rect(5, 5, 200, 287)

    def cliente_ficha(self, cliente, fill_color):
        #Bloco arredondado para cliente
        x, y = 10, self.get_y()
        self.set_fill_color(*fill_color)
        self.rect(x, y, 190, 8, style='F')
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(0, 0, 0)
        self.cell(0, 8, f"Cliente: {cliente['cliente']}", ln=True)
        self.ln(1)
        self.set_font("Helvetica", "", 11)
        #Dados do cliente
        for coluna in COLUNAS_DESEJADAS[1:]:
            titulo = coluna.replace('_', ' ').title()
            self.set_font("Helvetica", "B", 11)
            self.cell(50, 6, f"{titulo}:", border=0)
            self.set_font("Helvetica", "", 11)
            valor = str(cliente[coluna]) if cliente[coluna] is not None else ""
            if coluna == "valor_parcela" and int(cliente.get("dias_inadimplente", 0)) > 0:
                self.set_text_color(180, 0, 0)
            else:
                self.set_text_color(0, 0, 0)
            self.multi_cell(190, 6, valor)
        self.ln(2)
        # Linha divisória
        self.set_draw_color(0, 0, 70)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(3)

#Funções auxiliares
def gerar_grafico_dias_inadimplentes(df):
    df_inadimplentes = df[df["dias_inadimplente"] > 0]
    if df_inadimplentes.empty:
        return None
    plt.figure(figsize=(6,4))
    plt.hist(df_inadimplentes["dias_inadimplente"], 
             bins=range(0, df_inadimplentes["dias_inadimplente"].max()+5, 5), 
             color='#003366', edgecolor='black')
    plt.title("Distribuição de dias inadimplentes", fontsize=12)
    plt.xlabel("Dias de atraso")
    plt.ylabel("Quantidade de clientes")
    plt.tight_layout()
    caminho_img = "grafico_dias_inadimplentes.png"
    plt.savefig(caminho_img)
    plt.close()
    return caminho_img

def gerar_resumo_faixa(df, intervalo=5):
    df_inadimplentes = df[df["dias_inadimplente"] > 0]
    if df_inadimplentes.empty:
        return pd.DataFrame()
    max_dias = df_inadimplentes["dias_inadimplente"].max()
    bins = list(range(0, int(math.ceil(max_dias/intervalo)*intervalo)+intervalo, intervalo))
    df_inadimplentes["faixa"] = pd.cut(df_inadimplentes["dias_inadimplente"], bins=bins, right=True, include_lowest=True)
    resumo = df_inadimplentes.groupby("faixa", observed=False).agg(
        clientes=("cliente", "count"),
        valor_total=("valor_parcela", "sum")
    ).reset_index()
    return resumo

def cor_gradiente(valor, max_val):
    proporcao = min(valor / max_val, 1)
    r = int(255 * proporcao)
    g = int(200 * (1 - proporcao))
    b = 255 - r
    return (r, g, b)

def gerar_pdf(df, caminho_pdf):
    pdf = PDFRelatorio()
    pdf.add_page()
    cores = [(245,245,245), (230,230,250)]
    total_inadimplentes = 0
    valor_total_atrasado = 0.0

    for i, (_, row) in enumerate(df.iterrows()):
        pdf.cliente_ficha(row, fill_color=cores[i % 2])
        if int(row.get("dias_inadimplente",0)) > 0:
            total_inadimplentes +=1
            valor_total_atrasado += float(row.get("valor_parcela",0))

    #Resumo geral
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(0,0,70)
    pdf.ln(5)
    pdf.cell(0, 10, "Resumo Geral", ln=True)
    pdf.set_font("Helvetica", "", 12)
    pdf.set_text_color(0,0,0)
    pdf.ln(2)
    pdf.cell(0, 8, f"Total de clientes inadimplentes: {total_inadimplentes}", ln=True)
    pdf.cell(0, 8, f"Valor total atrasado: R$ {valor_total_atrasado:,.2f}", ln=True)

    #Tabela de faixas
    resumo_faixas = gerar_resumo_faixa(df, intervalo=5)
    if not resumo_faixas.empty:
        max_dias = resumo_faixas['faixa'].apply(lambda x:x.right).max()
        pdf.ln(5)
        pdf.set_font("Helvetica","B",14)
        pdf.set_text_color(0,0,70)
        pdf.cell(0,10,"Resumo por Faixa de Dias de Atraso", ln=True)
        pdf.set_font("Helvetica","B",12)
        pdf.set_fill_color(0,51,102)
        pdf.set_text_color(255,255,255)
        pdf.cell(60,8,"Faixa (dias)", border=1, align="C", fill=True)
        pdf.cell(60,8,"Qtd. Clientes", border=1, align="C", fill=True)
        pdf.cell(60,8,"Valor Total (R$)", border=1, align="C", fill=True)
        pdf.ln()
        pdf.set_font("Helvetica","",12)
        for _, row in resumo_faixas.iterrows():
            faixa = str(row["faixa"])
            clientes = int(row["clientes"])
            valor_total = row["valor_total"]
            cor = cor_gradiente(row["faixa"].right,max_dias)
            pdf.set_fill_color(*cor)
            pdf.set_text_color(255,255,255)
            pdf.cell(60,8,faixa,border=1,align="C",fill=True)
            pdf.cell(60,8,str(clientes),border=1,align="C",fill=True)
            pdf.cell(60,8,f"{valor_total:,.2f}",border=1,align="C",fill=True)
            pdf.ln()
        pdf.set_text_color(0,0,0)

    #Gráfico
    grafico_path = gerar_grafico_dias_inadimplentes(df)
    if grafico_path:
        pdf.ln(5)
        pdf.image(grafico_path, x=30, w=150)
        os.remove(grafico_path)

    pdf.output(caminho_pdf)
    messagebox.showinfo("Sucesso", f"PDF gerado com sucesso em:\n{caminho_pdf}")

#Dashboard no app
tree_resumo = None
def atualizar_tabela_resumo(df):
    global tree_resumo
    for row in tree_resumo.get_children():
        tree_resumo.delete(row)
    total_clientes = len(df)
    df_inad = df[df["dias_inadimplente"] >0]
    total_inad = len(df_inad)
    valor_total = df_inad["valor_parcela"].sum() if not df_inad.empty else 0.0
    tree_resumo.insert("", "end", values=("Total Clientes", total_clientes), tags=("normal",))
    tree_resumo.insert("", "end", values=("Inadimplentes", total_inad), tags=("inadimplente",))
    tree_resumo.insert("", "end", values=("Valor Total Atrasado", f"R$ {valor_total:,.2f}"), tags=("inadimplente",))
    tree_resumo.tag_configure("inadimplente", background="#ffcccc", foreground="#800000")
    tree_resumo.tag_configure("normal", background="#ccffcc", foreground="#006600")

def abrir_excel():
    caminho_excel = filedialog.askopenfilename(
        title="Selecione o arquivo Excel",
        filetypes=[("Arquivos Excel","*.xlsx *.xls")]
    )
    if not caminho_excel:
        return
    try:
        df = pd.read_excel(caminho_excel)
        df = df[COLUNAS_DESEJADAS]
    except Exception as e:
        messagebox.showerror("Erro", f"Erro ao ler o Excel:\n{e}")
        return
    caminho_pdf = filedialog.asksaveasfilename(
        defaultextension=".pdf",
        filetypes=[("PDF files","*.pdf")],
        title="Salvar relatório como"
    )
    if not caminho_pdf:
        return
    gerar_pdf(df,caminho_pdf)
    atualizar_tabela_resumo(df)

#Interface Tkinter
root = tk.Tk()
root.title("Gerador de Relatório de Inadimplência")
root.geometry("680x650")
root.configure(bg="#f7f8fa")

try:
    logo_img = Image.open(LOGO_PATH)
    logo_img = logo_img.resize((150,75))
    logo_tk = ImageTk.PhotoImage(logo_img)
    logo_label = tk.Label(root, image=logo_tk, bg="#f7f8fa")
    logo_label.pack(pady=15)
except Exception as e:
    print("Erro ao carregar logo:", e)

#Título
titulo_label = tk.Label(root, text="Gerador de Relatório de Inadimplência", font=("Helvetica",16,"bold"), bg="#f7f8fa", fg="#003366")
titulo_label.pack(pady=10)

#Botão estilizado
btn_upload = tk.Button(root, text="Selecionar Excel e Gerar PDF", font=("Helvetica",14,"bold"), bg="#003366", fg="white",
                       activebackground="#0055aa", activeforeground="white", relief="raised", bd=4, command=abrir_excel)
btn_upload.pack(pady=15, ipadx=10, ipady=5)

#Mini-dashboard
tree_resumo = ttk.Treeview(root, columns=("Descrição","Valor"), show="headings", height=3)
tree_resumo.heading("Descrição", text="Descrição")
tree_resumo.heading("Valor", text="Valor")
tree_resumo.column("Descrição", width=300, anchor="center")
tree_resumo.column("Valor", width=150, anchor="center")
tree_resumo.pack(pady=10)

root.mainloop()