import tkinter as tk
from tkinter import ttk, messagebox
from collections import deque
import multiprocessing as mp
import math
import psutil
from cpu_stress import EstressadorCPU

BG = '#151922'
PANEL = '#202633'
FG = '#e5eaf3'
MUTED = '#a6b2c5'
BLUE = '#65b9ff'
GREEN = '#83dfad'
AMBER = '#e8bc78'


class Interface:
    def __init__(self, janela):
        self.janela = janela
        self.estressador = EstressadorCPU()
        self.cpus = self.estressador.nucleos
        self.vars = {cpu: tk.StringVar(value='0') for cpu in self.cpus}
        self.historico = {cpu: deque(maxlen=60) for cpu in self.cpus}
        self.historico_stress = {cpu: deque(maxlen=60) for cpu in self.cpus}
        self.monitores = {}
        self.alvos = dict.fromkeys(self.cpus, 0)
        self.graficos = {}
        self.ativo = False
        self.janela.title('CPU Stress Tester | Controle por núcleo')
        self.janela.geometry('1100x760')
        self.janela.minsize(760, 550)
        self.janela.configure(bg=BG)
        self.janela.protocol('WM_DELETE_WINDOW', self.fechar)
        self.criar_interface()
        psutil.cpu_percent(interval=None, percpu=True)
        self.job = self.janela.after(1000, self.monitorar)

    def label(self, parent, texto, **kw):
        return tk.Label(parent, text=texto, bg=kw.pop('bg', BG), fg=kw.pop('fg', FG), font=kw.pop('font', ('Segoe UI', 10)), **kw)

    def criar_interface(self):
        topo = tk.Frame(self.janela, bg=BG, padx=18, pady=10)
        topo.pack(fill='x')
        self.label(topo, 'CPU STRESS TESTER', font=('Segoe UI', 22, 'bold')).pack(anchor='w')
        self.resumo = self.label(topo, f'{len(self.cpus)} processadores lógicos disponíveis', fg=MUTED)
        self.resumo.pack(anchor='w')
        estilo = ttk.Style()
        estilo.theme_use('clam')
        estilo.configure('TButton', padding=5)
        estilo.configure('TNotebook', background=BG)
        estilo.configure('TNotebook.Tab', padding=(14, 7))
        perfis = tk.Frame(self.janela, bg=BG, padx=18)
        perfis.pack(fill='x')
        self.label(perfis, 'Perfis de carga', font=('Segoe UI', 12, 'bold')).pack(anchor='w')
        linha = tk.Frame(perfis, bg=BG)
        linha.pack(fill='x', pady=4)
        self.geral = tk.StringVar(value='50')
        self.campo(linha, 'Todos (%)', self.geral)
        ttk.Button(linha, text='Uniforme', command=lambda: self.perfil('uniforme')).pack(side='left', padx=4)
        self.par = tk.StringVar(value='20')
        self.impar = tk.StringVar(value='10')
        self.campo(linha, 'Pares', self.par)
        self.campo(linha, 'Ímpares', self.impar)
        ttk.Button(linha, text='Alternado', command=lambda: self.perfil('alternado')).pack(side='left', padx=4)
        ttk.Button(linha, text='Zerar', command=lambda: self.perfil('zero')).pack(side='left', padx=4)
        linha2 = tk.Frame(perfis, bg=BG)
        linha2.pack(fill='x', pady=4)
        self.inicial = tk.StringVar(value='5')
        self.passo = tk.StringVar(value='5')
        self.fator = tk.StringVar(value='2')
        self.campo(linha2, 'Início (%)', self.inicial)
        self.campo(linha2, 'Passo (%)', self.passo)
        ttk.Button(linha2, text='Rampa linear', command=lambda: self.perfil('linear')).pack(side='left', padx=4)
        self.campo(linha2, 'Fator', self.fator)
        ttk.Button(linha2, text='Onda multiplicativa', command=lambda: self.perfil('onda')).pack(side='left', padx=4)
        self.label(perfis, 'Numeração da interface começa em 1. Perfis preenchem os campos; clique em Iniciar / Aplicar.', fg=MUTED).pack(anchor='w', pady=4)
        abas = ttk.Notebook(self.janela)
        abas.pack(fill='both', expand=True, padx=18, pady=8)
        controles = tk.Frame(abas, bg=BG)
        monitor = tk.Frame(abas, bg=BG)
        abas.add(controles, text='Controle individual')
        abas.add(monitor, text='Monitor de núcleos')
        legenda = tk.Frame(monitor, bg=BG)
        legenda.pack(fill='x', pady=(6, 2))
        for texto, cor in [('━ Uso total', BLUE), ('━ Estressador', GREEN), ('┄ Alvo', AMBER)]:
            self.label(legenda, texto, fg=cor).pack(side='left', padx=10)
        for pai, modo in [(controles, 'controle'), (monitor, 'monitor')]:
            canvas = tk.Canvas(pai, bg=BG, highlightthickness=0)
            barra = ttk.Scrollbar(pai, orient='vertical', command=canvas.yview)
            barra.pack(side='right', fill='y')
            canvas.pack(side='left', fill='both', expand=True)
            canvas.configure(yscrollcommand=barra.set)
            interior = tk.Frame(canvas, bg=BG)
            item = canvas.create_window((0, 0), window=interior, anchor='nw')
            interior.bind('<Configure>', lambda e, c=canvas: c.configure(scrollregion=c.bbox('all')))
            canvas.bind('<Configure>', lambda e, c=canvas, i=item: c.itemconfigure(i, width=e.width))
            for col in range(3):
                interior.grid_columnconfigure(col, weight=1, uniform='cpu')
            for i, cpu in enumerate(self.cpus):
                card = tk.Frame(interior, bg=PANEL, padx=10, pady=8)
                card.grid(row=i//3, column=i%3, sticky='nsew', padx=4, pady=4)
                self.label(card, f'Núcleo {i+1}  ·  CPU {cpu}', bg=PANEL, font=('Segoe UI', 11, 'bold')).pack(anchor='w')
                if modo == 'controle':
                    entrada = ttk.Entry(card, textvariable=self.vars[cpu], width=8)
                    entrada.pack(side='left', pady=8)
                    self.label(card, '%', bg=PANEL).pack(side='left')
                    ttk.Button(card, text='100%', command=lambda c=cpu: self.vars[c].set('100')).pack(side='right')
                    ttk.Button(card, text='0%', command=lambda c=cpu: self.vars[c].set('0')).pack(side='right', padx=3)
                else:
                    info = self.label(card, 'Total: --  |  Stress: 0.0%  |  Alvo: 0%', bg=PANEL, fg=MUTED)
                    info.pack(anchor='w')
                    graf = tk.Canvas(card, bg='#111923', height=75, highlightthickness=0)
                    graf.pack(fill='x', expand=True, pady=(5, 0))
                    self.graficos[cpu] = (graf, info)
        rodape = tk.Frame(self.janela, bg=BG, padx=18, pady=10)
        rodape.pack(fill='x')
        self.botao = ttk.Button(rodape, text='Iniciar / Aplicar', command=self.aplicar)
        self.botao.pack(side='left')
        self.stop = ttk.Button(rodape, text='Parar teste', command=self.parar, state='disabled')
        self.stop.pack(side='left', padx=8)
        self.status = self.label(rodape, 'Aguardando início', fg=MUTED)
        self.status.pack(side='left')
        self.label(self.janela, 'Atenção: monitore a temperatura. 0% significa nenhuma carga intencional do teste.', fg='#e8bc78').pack(pady=(0, 8))

        # cria um campo de entrada acompanhado de um texto
    # ex um campo chamado pares onde o usuario informa a carga desejada
    def campo(self, pai, nome, var):
        self.label(pai, nome).pack(side='left', padx=(7, 3))
        ttk.Entry(pai, textvariable=var, width=5).pack(side='left')


    # converte e valida os valores informados pelo usuario
    def numero(self, var, maximo=100):

        # substitui virgula por ponto e converte pra float
        # permite que o usuario informe valores decimais usando virgula
        v = float(var.get().replace(',', '.'))

        # verifica se o numero e finito e esta dentro do limite permitido
        # ex uma carga de 150% nao seria aceita
        if not math.isfinite(v) or not 0 <= v <= maximo:
            raise ValueError(f'Use um valor entre 0 e {maximo}.')

        return v


    # responsavel por gerar diferentes distribuicoes de carga
    # preenche automaticamente os campos de cada nucleo
    # sem iniciar ou alterar diretamente os processos de estresse
    def perfil(self, tipo):
        try:
            # aplica a mesma carga em todos os nucleos
            # ex todos os 12 nucleos recebem 50%
            if tipo == 'uniforme':
                valores = [self.numero(self.geral)] * len(self.cpus)

            # aplica cargas diferentes entre nucleos pares e impares
            # ex 10% 20% 10% 20% e assim por diante
            elif tipo == 'alternado':
                par, impar = self.numero(self.par), self.numero(self.impar)
                valores = [par if i % 2 == 0 else impar for i in range(1, len(self.cpus)+1)]

            # zera a carga configurada em todos os nucleos
            elif tipo == 'zero':
                valores = [0] * len(self.cpus)

            else:
                # obtem a carga inicial da rampa ou da onda
                atual = self.numero(self.inicial)

                # na rampa utiliza um incremento fixo
                # na onda utiliza um fator multiplicativo
                passo = self.numero(self.passo) if tipo == 'linear' else self.numero(self.fator, 100)

                valores = []

                # calcula a carga de cada nucleo
                for _ in self.cpus:
                    valores.append(atual)

                    # na rampa soma o passo a carga anterior
                    # ex 5% 10% 15% 20% com passo de 5
                    # na onda multiplica a carga anterior pelo fator
                    # ex 5% 10% 20% 40% com fator de 2
                    # min impede que a carga ultrapasse 100%
                    atual = min(100, atual + passo if tipo == 'linear' else atual * passo)

            # associa cada nucleo a sua respectiva carga
            # zip permite percorrer as duas listas ao mesmo tempo
            for cpu, valor in zip(self.cpus, valores):

                # atualiza o campo de entrada removendo zeros desnecessarios
                self.vars[cpu].set(f'{valor:g}')

        except ValueError as exc:
            # exibe uma mensagem caso algum valor seja invalido
            messagebox.showerror('Perfil inválido', str(exc))


    # inicia o teste ou atualiza as cargas caso ja esteja executando
    def aplicar(self):
        try:
            # obtem e valida as cargas informadas na interface
            # cria um dicionario associando cada cpu a sua carga
            cargas = {cpu: self.numero(var) for cpu, var in self.vars.items()}

            # se o teste ja estiver ativo apenas atualiza as cargas
            # ex altera um nucleo de 20% pra 50% sem recriar o processo
            if self.ativo:
                self.estressador.atualizar(cargas)

            else:
                # inicia os processos e seus respectivos monitores
                self.estressador.iniciar(cargas)
                self.iniciar_monitores()

            # guarda as cargas desejadas pra exibir nos graficos
            self.alvos = cargas

            # informa que o teste esta em execucao
            self.ativo = True

            # habilita o botao de parada e atualiza o status
            self.stop.configure(state='normal')
            self.status.configure(text='Teste em execução', fg='#83dfad')

        except Exception as exc:
            messagebox.showerror('Erro', str(exc))


    # encerra o teste de estresse e atualiza o estado da interface
    def parar(self):

        # encerra todos os processos de estresse
        self.estressador.parar()

        # remove os monitores dos processos encerrados
        self.monitores.clear()

        # informa que o teste nao esta mais ativo
        self.ativo = False

        # zera os alvos exibidos no monitor
        self.alvos = dict.fromkeys(self.cpus, 0)

        # desabilita o botao de parada e atualiza o status
        self.stop.configure(state='disabled')
        self.status.configure(text='Teste interrompido', fg=MUTED)


    # cria um monitor pra cada processo de estresse
    # permite medir apenas o consumo gerado pelo estressador
    # sem considerar diretamente o consumo dos outros programas
    def iniciar_monitores(self):

        # remove os monitores anteriores
        self.monitores.clear()

        # percorre cada nucleo e seu respectivo processo
        for cpu, processo in self.estressador.processos.items():
            try:
                # identifica o processo pelo seu pid
                # pid e um identificador unico do processo no sistema
                monitor = psutil.Process(processo.pid)

                # realiza a primeira leitura pra preparar as proximas medicoes
                # o psutil precisa comparar o consumo entre duas leituras
                monitor.cpu_percent(interval=None)

                # guarda o monitor associado ao nucleo
                self.monitores[cpu] = monitor

            except (psutil.Error, OSError):
                # ignora processos que nao puderam ser acessados
                pass


    # mede a carga gerada exclusivamente pelo processo de estresse
    # ex o nucleo pode estar com 30% de uso total mas apenas
    # 20% estarem sendo gerados pelo estressador
    def medir_stress(self, cpu):

        # se o teste estiver parado retorna zero
        if not self.ativo:
            return 0.0

        # busca o monitor associado ao nucleo
        monitor = self.monitores.get(cpu)

        # retorna none caso o monitor nao esteja disponivel
        if monitor is None:
            return None

        try:
            # calcula o consumo de cpu desde a ultima leitura
            # interval none permite medir sem bloquear a interface
            # 100% representa o uso completo de um processador logico
            return monitor.cpu_percent(interval=None)

        except (psutil.Error, OSError):
            # retorna none caso nao seja possivel realizar a medicao
            return None


    # responsavel por atualizar os graficos a cada segundo
    # apresenta o uso total do nucleo a carga gerada pelo estressador
    # e a carga desejada configurada pelo usuario
    def monitorar(self):

        # obtem a porcentagem de uso total de cada nucleo logico
        # inclui o estressador o sistema operacional e outros programas
        usos = psutil.cpu_percent(interval=None, percpu=True)

        # verifica se algum processo de estresse parou inesperadamente
        # caso isso aconteca encerra todo o teste
        if self.ativo and not self.estressador.esta_ativo():
            self.parar()
            self.status.configure(text='Falha em um processo: teste encerrado', fg='#ff9b9b')

        # calcula a media de uso de todos os processadores logicos
        # ex com 4 nucleos em 20% 40% 60% e 80% a media sera 50%
        self.resumo.configure(text=f'{len(self.cpus)} processadores lógicos | Uso global: {sum(usos)/max(1,len(usos)):.1f}%')

        # percorre todos os nucleos disponiveis
        for cpu in self.cpus:

            # evita acessar um indice inexistente na lista de usos
            if cpu >= len(usos):
                continue

            # obtem o uso total do nucleo
            valor = usos[cpu]

            # adiciona a medicao ao historico do grafico
            self.historico[cpu].append(valor)

            # mede e armazena a carga gerada pelo estressador
            stress = self.medir_stress(cpu)
            self.historico_stress[cpu].append(stress)

            # obtem o grafico e o texto informativo do nucleo
            graf, info = self.graficos[cpu]

            # obtem a carga desejada
            alvo = self.alvos[cpu]

            # caso nao exista medicao exibe dois tracos
            # caso contrario exibe o valor com uma casa decimal
            texto_stress = '--' if stress is None else f'{stress:.1f}%'

            # atualiza os valores apresentados acima do grafico
            info.configure(text=f'Total: {valor:.1f}%  |  Stress: {texto_stress}  |  Alvo: {alvo:.2f}%')

            # obtem a largura e a altura atual do grafico
            # max garante que nenhuma dimensao seja menor que 2
            w, h = max(2, graf.winfo_width()), max(2, graf.winfo_height())

            # limpa o desenho anterior pra desenhar o grafico atualizado
            graf.delete('all')

            # cria as linhas horizontais de referencia
            # representam 25% 50% e 75% de utilizacao
            for pct in (25, 50, 75):
                y = h * (1-pct/100)
                graf.create_line(0, y, w, y, fill='#29394c')

            # cria as linhas verticais pra dividir o grafico
            for j in range(1, 6):
                graf.create_line(w*j/6, 0, w*j/6, h, fill='#29394c')

            # calcula a altura da linha que representa a carga desejada
            # quanto maior a carga mais alta fica a linha no grafico
            if self.ativo:
                y = max(1, min(h-1, h*(1-alvo/100)))

            # obtem o historico de uso total do nucleo
            dados = self.historico[cpu]

            # converte as porcentagens do historico em coordenadas x e y
            # x representa o momento da medicao
            # y representa a altura de acordo com a porcentagem
            # o grafico comporta ate 60 medicoes
            pontos = [(w*(60-len(dados)+i)/59, h-1-(h-2)*v/100) for i,v in enumerate(dados)]

            # precisa de pelo menos dois pontos pra desenhar uma linha
            if len(pontos) >= 2:

                # preenche a area abaixo da linha de uso total
                graf.create_polygon(pontos[0][0], h, *[v for p in pontos for v in p], pontos[-1][0], h, fill='#203b52', outline='')

                # desenha a linha azul representando o uso total do nucleo
                graf.create_line(*[v for p in pontos for v in p], fill=BLUE, width=2)

            # obtem o historico de consumo do estressador
            dados_stress = self.historico_stress[cpu]

            # armazena as coordenadas da linha verde
            segmento = []

            # percorre todas as medicoes do estressador
            for i, v in enumerate(dados_stress):

                # caso uma medicao esteja indisponivel interrompe a linha
                # evita representar uma medicao inexistente como zero
                if v is None:

                    # quatro coordenadas representam dois pontos x e y
                    if len(segmento) >= 4:
                        graf.create_line(*segmento, fill=GREEN, width=2)

                    segmento = []
                    continue

                # converte a medicao em coordenadas do grafico
                # max e min limitam a representacao visual entre 0 e 100%
                segmento.extend((w*(60-len(dados_stress)+i)/59, h-1-(h-2)*max(0,min(100,v))/100))

            # desenha a linha verde representando o consumo do estressador
            if len(segmento) >= 4:
                graf.create_line(*segmento, fill=GREEN, width=2)

            # desenha a linha amarela tracejada representando o alvo
            # ex se o alvo for 20% a linha fica na altura de 20%
            if self.ativo:
                graf.create_line(0, y, w, y, fill=AMBER, dash=(4, 3))

        # agenda uma nova atualizacao depois de 1000ms
        # permite atualizar os graficos sem bloquear a interface
        self.job = self.janela.after(1000, self.monitorar)


    # encerra o programa de forma segura quando a janela e fechada
    def fechar(self):

        # cancela a proxima atualizacao dos graficos
        self.janela.after_cancel(self.job)

        # encerra os processos pra nao continuarem consumindo cpu
        self.estressador.parar()

        # fecha a janela do programa
        self.janela.destroy()


if __name__ == '__main__':
    mp.freeze_support()
    janela = tk.Tk()
    try:
        app = Interface(janela)
    except Exception as exc:
        messagebox.showerror('Falha na inicialização', str(exc))
        janela.destroy()
    else:
        janela.mainloop()
