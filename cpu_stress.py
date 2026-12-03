import multiprocessing as mp
import time
import math
import psutil

# Retorna uma lista ordenada dos núcleos lógicos que o programa pode utilizar
# [0, 1, 2, 3]
def nucleos_disponiveis():
    return sorted(psutil.Process().cpu_affinity())


# responsavel por gerar carga em um nucleo especifico alternando entre
# processamento e descanso e ajustando o tempo de trabalho de acordo
# com a diferenca entre a carga desejada e a carga real
# ex se a carga desejada for 20% o processo deve trabalhar cerca de
# 20% do tempo e descansar nos outros 80%
def trabalhador(parar, carga, cpu, pronto):
    try:
        # obtem o processo atual
        p = psutil.Process()

        # restringe o processo ao nucleo escolhido
        # ex se cpu for 2 o processo so podera executar na cpu 2
        p.cpu_affinity([cpu])

        # verifica se o processo foi vinculado corretamente
        if p.cpu_affinity() != [cpu]:
            raise RuntimeError('Afinidade não confirmada')

        # avisa que o processo foi iniciado corretamente
        pronto.send(None)

    except Exception as exc:
        # envia o erro caso ocorra algum problema
        pronto.send(str(exc))
        return

    finally:
        pronto.close()

    x = 123456789  # valor inicial pras operacoes matematicas
    periodo = 0.1  # cada ciclo dura 100ms

    # retorna o tempo total de cpu consumido pelo processo
    # user representa o tempo executando o programa
    # system representa o tempo executando operacoes do sistema
    def tempo_cpu():
        t = p.cpu_times()
        return t.user + t.system

    anterior = None  # guarda a carga anterior
    credito = 0.0    # guarda a diferenca acumulada de consumo

    # registra os tempos iniciais
    ultimo_wall = time.perf_counter()
    ultimo_cpu = tempo_cpu()

    # continua executando enquanto nao receber o sinal de parada
    while not parar.is_set():

        # converte a porcentagem em uma fracao
        # ex 20% se torna 0.2
        alvo = carga.value / 100.0

        agora = time.perf_counter()  # tempo atual
        consumido = tempo_cpu()      # tempo de cpu consumido

        # zera a compensacao caso a carga seja alterada
        # ex quando o usuario muda a carga de 20% pra 50%
        if alvo != anterior:
            credito = 0.0
            anterior = alvo

        else:
            # calcula quanto tempo passou desde o ultimo ciclo
            tempo_decorrido = agora - ultimo_wall

            # calcula quanto tempo de cpu foi realmente utilizado
            cpu_consumida = consumido - ultimo_cpu

            # calcula a diferenca entre o consumo esperado e o real
            # ex se deveria consumir 20ms mas consumiu 27ms
            # o credito diminui em 7ms pra compensar no proximo ciclo
            credito += alvo * tempo_decorrido - cpu_consumida

            # limita o credito pra evitar compensacoes exageradas
            # permite uma divida de ate 500ms ou um credito de ate 150ms
            credito = max(-0.5, min(0.15, credito))

        # atualiza os tempos de referencia pro proximo ciclo
        ultimo_wall = agora
        ultimo_cpu = consumido

        # se a carga for zero apenas aguarda 100ms
        # assim o nucleo fica livre pro sistema e outros programas
        if alvo <= 0:
            parar.wait(periodo)
            continue

        # se a carga for 100% utiliza todo o ciclo pra processamento
        if alvo >= 1:
            duracao = periodo
        else:
            # calcula o tempo de trabalho considerando o credito
            # ex com alvo de 20% e sem credito trabalha por 20ms
            # se tiver um credito negativo de 5ms trabalha por 15ms
            # max e min garantem que a duracao fique entre 0 e 100ms
            duracao = max(
                0.0,
                min(periodo, alvo * periodo + credito)
            )

        fim = agora + periodo     # momento em que o ciclo termina
        limite = agora + duracao  # momento em que o processamento termina

        # executa operacoes matematicas repetidamente pra ocupar a cpu
        # as operacoes nao possuem um resultado util pro programa
        # servem apenas pra gerar trabalho pro processador
        while time.perf_counter() < limite:
            for _ in range(256):
                x = (x * 1664525 + 1013904223) & 0xFFFFFFFF
                x ^= x >> 13

        # descansa pelo tempo restante do ciclo
        # ex se trabalhou por 20ms descansa por aproximadamente 80ms
        # se a carga for 100% nao existe esse periodo de descanso
        if alvo < 1:
            parar.wait(max(0.0, fim - time.perf_counter()))


# classe responsavel por gerenciar os processos de estresse
# identifica os nucleos disponiveis armazena as cargas desejadas
# e controla a inicializacao e o encerramento dos processos
class EstressadorCPU:
    def __init__(self):
        # identifica os nucleos logicos disponiveis
        self.nucleos = nucleos_disponiveis()

        # define o metodo de criacao dos processos
        # spawn inicia um novo interpretador python pra cada processo
        self.ctx = mp.get_context('spawn')

        # evento utilizado pra sinalizar a parada dos processos
        self.parar_evento = None

        # armazena os processos responsaveis por estressar cada nucleo
        self.processos = {}

        # armazena as cargas compartilhadas com cada processo
        # ex cpu 0 com 20% e cpu 1 com 50%
        self.cargas = {}

    # retorna a quantidade de nucleos logicos disponiveis
    # ex um processador com 6 nucleos fisicos e 12 logicos retorna 12
    @staticmethod
    def quantidade_processadores():
        return len(nucleos_disponiveis())

    # verifica se todos os nucleos receberam cargas validas
    # evita iniciar o teste com valores incorretos ou nucleos faltando
    def validar(self, cargas):

        # compara os nucleos informados com os nucleos disponiveis
        # ex se existem 8 nucleos todos os 8 precisam ter uma carga definida
        # mesmo que alguns estejam com 0%
        if set(cargas) != set(self.nucleos):
            raise ValueError('Informe a carga de todos os processadores disponíveis.')

        # converte todas as cargas pra float permitindo valores decimais
        # ex uma carga de 12 virgula 5 por cento
        valores = {cpu: float(v) for cpu, v in cargas.items()}

        # verifica se as cargas sao numeros finitos entre 0 e 100
        # ex valores como 120 ou menos 10 ou infinito nao sao aceitos
        if any(not math.isfinite(v) or not 0 <= v <= 100 for v in valores.values()):
            raise ValueError('As cargas devem estar entre 0 e 100%.')

        # retorna as cargas depois de validar todos os valores
        return valores

        # inicia os processos de estresse de acordo com a carga definida
    # cria um processo pra cada nucleo e verifica se todos foram
    # iniciados corretamente antes de confirmar o inicio do teste
    def iniciar(self, cargas):

        # impede que outro teste seja iniciado enquanto existe um em execucao
        if self.processos:
            raise RuntimeError('Pare o teste anterior primeiro.')

        # caso seja informado apenas um numero aplica a mesma carga em todos
        # ex informar 50 faz com que todos os nucleos recebam 50%
        if isinstance(cargas, (int, float)):
            cargas = dict.fromkeys(self.nucleos, cargas)

        # valida as cargas antes de criar os processos
        cargas = self.validar(cargas)

        # cria um evento compartilhado pra sinalizar a parada dos processos
        self.parar_evento = self.ctx.Event()

        # armazena as conexoes utilizadas na comunicacao com os processos
        conexoes = []

        try:
            # percorre cada nucleo e sua respectiva carga
            for cpu, valor in cargas.items():

                # cria uma variavel compartilhada entre os processos
                # permite alterar a carga sem precisar reiniciar o teste
                # d indica que o valor pode conter casas decimais
                compartilhada = self.ctx.Value('d', valor)

                # cria um canal de comunicacao de sentido unico
                # o trabalhador envia e o processo principal recebe
                receber, enviar = self.ctx.Pipe(duplex=False)

                # cria o processo responsavel por estressar o nucleo
                # passa o evento de parada a carga o nucleo e a conexao
                # daemon faz com que o processo seja encerrado na saida normal do programa
                processo = self.ctx.Process(
                    target=trabalhador,
                    args=(self.parar_evento, compartilhada, cpu, enviar),
                    daemon=True
                )

                # guarda a conexao junto com o nucleo correspondente
                conexoes.append((cpu, receber))

                try:
                    # inicia a execucao do processo
                    processo.start()

                finally:
                    # fecha a ponta de envio no processo principal
                    enviar.close()

                # guarda o processo e sua carga compartilhada
                self.processos[cpu] = processo
                self.cargas[cpu] = compartilhada

            # define um prazo total de 15 segundos pra receber as confirmacoes
            prazo = time.monotonic() + 15

            # verifica se todos os processos foram iniciados corretamente
            for cpu, receber in conexoes:

                # aguarda a resposta do processo dentro do tempo restante
                # caso nao responda dentro do prazo gera um erro
                if not receber.poll(max(0, prazo - time.monotonic())):
                    raise RuntimeError(f'CPU {cpu}: tempo limite de inicialização.')

                # recebe a resposta enviada pelo trabalhador
                erro = receber.recv()

                # none indica que o processo foi iniciado corretamente
                # qualquer outra resposta indica um erro na inicializacao
                if erro is not None:
                    raise RuntimeError(f'CPU {cpu}: {erro}')

        except Exception:
            # caso algum processo falhe encerra todo o teste
            # evita deixar processos executando sem controle
            self.parar()
            raise

        finally:
            # fecha todas as conexoes de recebimento
            for _, receber in conexoes:
                receber.close()

        # retorna a quantidade de processos criados
        return len(self.processos)


    # altera as cargas dos nucleos durante a execucao do teste
    # ex mudar a cpu 2 de 20% pra 80% sem reiniciar o processo
    def atualizar(self, cargas):

        # verifica se as novas cargas sao validas
        cargas = self.validar(cargas)

        # impede a atualizacao caso o teste nao esteja executando
        if not self.esta_ativo():
            raise RuntimeError('Teste não está ativo.')

        # atualiza o valor compartilhado de cada nucleo
        # o trabalhador le esse novo valor no proximo ciclo
        for cpu, valor in cargas.items():
            self.cargas[cpu].value = valor


    # verifica se existem processos e se todos continuam executando
    # ex se existem 12 processos e um deles falhar retorna false
    def esta_ativo(self):
        return bool(self.processos) and all(p.is_alive() for p in self.processos.values())


    # encerra todos os processos de estresse e libera os recursos utilizados
    # primeiro tenta encerrar normalmente e caso algum processo
    # continue executando forca seu encerramento
    def parar(self):

        # envia o sinal de parada pra todos os trabalhadores
        if self.parar_evento is not None:
            self.parar_evento.set()

        # define um prazo total de 1 segundo pro encerramento normal
        prazo = time.monotonic() + 1

        # aguarda cada processo terminar dentro do tempo restante
        for p in self.processos.values():
            p.join(max(0, prazo - time.monotonic()))

        # verifica se algum processo ainda esta executando
        for p in self.processos.values():

            # caso nao tenha encerrado normalmente forca sua parada
            if p.is_alive():
                p.terminate()

                # aguarda a confirmacao do encerramento
                p.join()

            # libera os recursos associados ao processo
            p.close()

        # limpa os processos e as cargas armazenadas
        self.processos.clear()
        self.cargas.clear()

        # remove a referencia ao evento de parada
        # deixando o estressador pronto pra iniciar outro teste
        self.parar_evento = None
