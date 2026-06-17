from flask import Flask, request, redirect, url_for, render_template_string
import pymysql
import os

app = Flask(__name__)
app.secret_key = 'chave_secreta_para_alertas'


def obter_conexao():
    # O Render injeta automaticamente a variável DATABASE_URL se usarmos o banco deles (PostgreSQL)
    db_url = os.environ.get('DATABASE_URL')

    if db_url:
        import psycopg2
        from psycopg2.extras import RealDictCursor
        # Conexão automática com o banco de dados PostgreSQL da nuvem (Render)
        return psycopg2.connect(db_url, cursor_factory=RealDictCursor)
    else:
        # Garantia: Se estiver rodando no seu PC local, continua usando o seu MySQL perfeitamente
        return pymysql.connect(
            host='localhost',
            user='root',
            password='senai@123',
            database='locadora_carros',
            cursorclass=pymysql.cursors.DictCursor
        )


def criar_tabelas_se_nao_existirem():
    # Só roda a criação automática se estiver na nuvem (PostgreSQL)
    if os.environ.get('DATABASE_URL'):
        conexao = obter_conexao()
        cursor = conexao.cursor()
        script_sql = """
        CREATE TABLE IF NOT EXISTS cliente (
            id SERIAL PRIMARY KEY, 
            nome VARCHAR(255) NOT NULL, 
            cpf VARCHAR(20) NOT NULL, 
            telefone VARCHAR(20), 
            cnh VARCHAR(20)
        );
        CREATE TABLE IF NOT EXISTS veiculo (
            id SERIAL PRIMARY KEY, 
            marca VARCHAR(255) NOT NULL, 
            modelo VARCHAR(255) NOT NULL, 
            placa VARCHAR(20) NOT NULL
        );
        CREATE TABLE IF NOT EXISTS aluguel (
            id SERIAL PRIMARY KEY, 
            cliente_id INT REFERENCES cliente(id) ON DELETE CASCADE, 
            veiculo_id INT REFERENCES veiculo(id) ON DELETE CASCADE, 
            data_retirada VARCHAR(50), 
            data_devolucao VARCHAR(50)
        );
        """
        try:
            cursor.execute(script_sql)
            conexao.commit()
            print("Tabelas verificadas/criadas com sucesso no Postgres!")
        except Exception as e:
            print("Erro ao criar tabelas:", e)
        finally:
            cursor.close()
            conexao.close()


# Executa a verificação assim que o servidor do site inicia
criar_tabelas_se_nao_existirem()

# ==========================================
# ESTILO CSS COMPARTILHADO (LAYOUT BASE)
# ==========================================
LAYOUT_BASE = """
<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Auto Charuri - Locadora</title>
    <style>
        :root {
            --bg-principal: #f4f6f9;
            --bg-card: #ffffff;
            --texto-escuro: #2c3e50;
            --texto-claro: #7f8c8d;
            --cor-primaria: #34495e;
            --cor-destaque: #f1c40f;
            --cor-destaque-hover: #f39c12;
            --cor-sucesso: #2ecc71;
            --cor-perigo: #e74c3c;
            --borda: #e2e8f0;
        }

        * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
        body { background-color: var(--bg-principal); color: var(--texto-escuro); min-height: 100vh; }

        .navbar { display: flex; justify-content: space-between; align-items: center; padding: 15px 40px; background-color: var(--cor-primaria); color: white; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
        .navbar-brand { font-size: 22px; font-weight: 700; letter-spacing: 0.5px; display: flex; align-items: center; gap: 8px; }
        .navbar-brand span { color: var(--cor-destaque); }
        .navbar-links { display: flex; gap: 10px; }
        .navbar-links a { color: #ecf0f1; text-decoration: none; padding: 10px 18px; border-radius: 6px; font-weight: 500; font-size: 15px; transition: all 0.3s ease; }
        .navbar-links a:hover { background-color: rgba(255,255,255,0.1); color: white; }
        .navbar-links a.ativo { background-color: var(--cor-destaque); color: var(--cor-primaria); font-weight: 600; box-shadow: 0 2px 4px rgba(0,0,0,0.15); }

        .container { padding: 40px; max-width: 1300px; margin: 0 auto; }
        h2 { font-size: 26px; font-weight: 600; margin-bottom: 25px; color: var(--cor-primaria); display: flex; align-items: center; gap: 10px; }
        h3 { font-size: 20px; font-weight: 600; margin: 35px 0 15px 0; color: var(--cor-primaria); }

        .card { background: var(--bg-card); padding: 30px; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.05); border: 1px solid var(--borda); margin-bottom: 30px; }
        .card h4 { font-size: 18px; margin-bottom: 20px; color: var(--cor-primaria); border-bottom: 2px solid var(--bg-principal); padding-bottom: 10px; }
        .form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin-bottom: 20px; }
        .form-group { display: flex; flex-direction: column; gap: 8px; }
        .form-group label { font-size: 14px; font-weight: 600; color: var(--texto-escuro); }
        .form-control, .form-select { width: 100%; padding: 11px 15px; border: 1px solid var(--borda); border-radius: 8px; font-size: 15px; background-color: #fafbfc; transition: all 0.3s ease; color: var(--texto-escuro); }
        .form-control:focus, .form-select:focus { border-color: #a0aec0; background-color: #fff; outline: none; box-shadow: 0 0 0 3px rgba(160,174,192,0.15); }

        .btn { padding: 12px 24px; border: none; border-radius: 8px; cursor: pointer; font-weight: 600; font-size: 15px; transition: all 0.2s ease; display: inline-flex; align-items: center; justify-content: center; gap: 8px; }
        .btn-submit { background-color: var(--cor-destaque); color: var(--cor-primaria); width: max-content; align-self: flex-end; }
        .btn-submit:hover { background-color: var(--cor-destaque-hover); transform: translateY(-1px); }
        .btn-danger-sm { color: var(--cor-perigo); text-decoration: none; font-weight: 600; padding: 6px 12px; border-radius: 6px; transition: all 0.2s ease; font-size: 14px; }
        .btn-danger-sm:hover { background-color: rgba(231,76,60,0.1); }

        .table-responsive { width: 100%; overflow-x: auto; background: var(--bg-card); border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.05); border: 1px solid var(--borda); }
        .table { width: 100%; border-collapse: collapse; text-align: left; background: white; font-size: 15px; }
        .table th { background-color: #f8fafc; color: var(--cor-primaria); font-weight: 600; padding: 16px 20px; border-bottom: 2px solid var(--borda); text-transform: uppercase; font-size: 12px; letter-spacing: 0.5px; }
        .table td { padding: 16px 20px; border-bottom: 1px solid var(--borda); color: var(--texto-escuro); }
        .table tbody tr:last-child td { border-bottom: none; }
        .table-striped tbody tr:nth-child(even) { background-color: #f8fafc; }
        .table tbody tr:hover { background-color: rgba(52,73,94,0.02); }
        .sem-dados { text-align: center; color: var(--texto-claro); padding: 30px !important; font-style: italic; }
    </style>
</head>
<body>

<header class="navbar">
    <div class="navbar-brand">
        Auto <span>Charuri</span>
    </div>
    <nav class="navbar-links">
        <a href="{{ url_for('gerenciar_clientes') }}" class="{% if 'cliente' in request.endpoint %}ativo{% endif %}">Clientes</a>
        <a href="{{ url_for('gerenciar_veiculos') }}" class="{% if 'veiculo' in request.endpoint %}ativo{% endif %}">Veículos</a>
        <a href="{{ url_for('listar_alugueis') }}" class="{% if 'aluguel' in request.endpoint %}ativo{% endif %}">Aluguéis</a>
    </nav>
</header>

<main class="container">
    {% block content %}{% endblock %}
</main>

</body>
</html>
"""

# ==========================================
# TEMPLATES HTML DAS TELAS (STRINGS)
# ==========================================

HTML_ALUGUEIS = LAYOUT_BASE.replace("{% block content %}{% endblock %}", """
<h2>Gerenciar Aluguéis</h2>

<div class="card">
    <h4>Registrar Novo Aluguel</h4>
    <form method="POST" action="{{ url_for('listar_alugueis') }}">
        <div class="form-grid">
            <div class="form-group">
                <label for="cliente_id">Selecione o Cliente</label>
                <select class="form-select" id="cliente_id" name="cliente_id" required>
                    <option value="" disabled selected>Escolha um cliente...</option>
                    {% for cliente in clientes %}
                    <option value="{{ cliente.id }}">{{ cliente.nome }}</option>
                    {% endfor %}
                </select>
            </div>

            <div class="form-group">
                <label for="veiculo_id">Selecione o Veículo</label>
                <select class="form-select" id="veiculo_id" name="veiculo_id" required>
                    <option value="" disabled selected>Escolha um veículo...</option>
                    {% for veiculo in veiculos %}
                    <option value="{{ veiculo.id }}">{{ veiculo.modelo }} ({{ veiculo.placa }})</option>
                    {% endfor %}
                </select>
            </div>

            <div class="form-group">
                <label for="data_retirada">Data do Aluguel</label>
                <input type="datetime-local" class="form-control" id="data_retirada" name="data_retirada" required>
            </div>
        </div>
        <div style="display: flex; justify-content: flex-end;">
            <button type="submit" class="btn btn-submit">Confirmar Aluguel</button>
        </div>
    </form>
</div>

<h3>Histórico de Aluguéis Ativos</h3>
<div class="table-responsive">
    <table class="table table-striped">
        <thead>
            <tr>
                <th>ID Aluguel</th>
                <th>Cliente</th>
                <th>Veículo</th>
                <th>Data da Operação</th>
                <th style="text-align: right;">Ações</th>
            </tr>
        </thead>
        <tbody>
            {% for aluguel in alugueis %}
            <tr>
                <td><strong>#{{ aluguel.id }}</strong></td>
                <td>{{ aluguel.nome_cliente }}</td>
                <td>{{ aluguel.modelo_veiculo }}</td>
                <td>{{ aluguel.data_retirada }}</td>
                <td style="text-align: right;">
                    <a href="{{ url_for('deletar_aluguel', id=aluguel.id) }}" class="btn-danger-sm" onclick="return confirm('Deseja realmente encerrar este aluguel?')">Encerrar</a>
                </td>
            </tr>
            {% else %}
            <tr>
                <td colspan="5" class="sem-dados">Nenhum aluguel registrado no momento.</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</div>
""")

HTML_CLIENTES = LAYOUT_BASE.replace("{% block content %}{% endblock %}", """
<h2>Gerenciar Clientes</h2>

<div class="card">
    <h4>Cadastrar Novo Cliente</h4>
    <form method="POST" action="{{ url_for('gerenciar_clientes') }}">
        <div class="form-grid">
            <div class="form-group">
                <label for="nome">Nome Completo</label>
                <input type="text" class="form-control" id="nome" name="nome" placeholder="Ex: João Silva" required>
            </div>
            <div class="form-group">
                <label for="cpf">CPF</label>
                <input type="text" class="form-control" id="cpf" name="cpf" placeholder="000.000.000-00" required>
            </div>
            <div class="form-group">
                <label for="telefone">Telefone</label>
                <input type="text" class="form-control" id="telefone" name="telefone" placeholder="(00) 00000-0000" required>
            </div>
        </div>
        <div style="display: flex; justify-content: flex-end;">
            <button type="submit" class="btn btn-submit">Salvar Cliente</button>
        </div>
    </form>
</div>

<h3>Clientes Cadastrados</h3>
<div class="table-responsive">
    <table class="table table-striped">
        <thead>
            <tr>
                <th>ID</th>
                <th>Nome</th>
                <th>CPF</th>
                <th>Telefone</th>
                <th style="text-align: right;">Ações</th>
            </tr>
        </thead>
        <tbody>
            {% for cliente in lista_clientes %}
            <tr>
                <td><strong>#{{ cliente.id }}</strong></td>
                <td>{{ cliente.nome }}</td>
                <td>{{ cliente.cpf }}</td>
                <td>{{ cliente.telefone }}</td>
                <td style="text-align: right;">
                    <a href="{{ url_for('deletar_cliente', id=cliente.id) }}" class="btn-danger-sm" onclick="return confirm('Deseja realmente excluir este cliente?')">Excluir</a>
                </td>
            </tr>
            {% else %}
            <tr>
                <td colspan="5" class="sem-dados">Nenhum cliente cadastrado.</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</div>
""")

HTML_VEICULOS = LAYOUT_BASE.replace("{% block content %}{% endblock %}", """
<h2>Gerenciar Veículos</h2>

<div class="card">
    <h4>Cadastrar Novo Veículo</h4>
    <form method="POST" action="{{ url_for('gerenciar_veiculos') }}">
        <div class="form-grid">
            <div class="form-group">
                <label for="marca">Marca</label>
                <input type="text" class="form-control" id="marca" name="marca" placeholder="Ex: Chevrolet" required>
            </div>
            <div class="form-group">
                <label for="modelo">Modelo</label>
                <input type="text" class="form-control" id="modelo" name="modelo" placeholder="Ex: Onix" required>
            </div>
            <div class="form-group">
                <label for="placa">Placa</label>
                <input type="text" class="form-control" id="placa" name="placa" placeholder="ABC-1234" required>
            </div>
        </div>
        <div style="display: flex; justify-content: flex-end;">
            <button type="submit" class="btn btn-submit">Salvar Veículo</button>
        </div>
    </form>
</div>

<h3>Frota de Veículos</h3>
<div class="table-responsive">
    <table class="table table-striped">
        <thead>
            <tr>
                <th>ID</th>
                <th>Marca</th>
                <th>Modelo</th>
                <th>Placa</th>
                <th style="text-align: right;">Ações</th>
            </tr>
        </thead>
        <tbody>
            {% for veiculo in veiculos %}
            <tr>
                <td><strong>#{{ veiculo.id }}</strong></td>
                <td>{{ veiculo.marca }}</td>
                <td>{{ veiculo.modelo }}</td>
                <td><span style="background: #e2e8f0; padding: 4px 8px; border-radius: 4px; font-weight: 600; font-family: monospace;">{{ veiculo.placa }}</span></td>
                <td style="text-align: right;">
                    <a href="{{ url_for('deletar_veiculo', id=veiculo.id) }}" class="btn-danger-sm" onclick="return confirm('Deseja realmente excluir este veículo?')">Excluir</a>
                </td>
            </tr>
            {% else %}
            <tr>
                <td colspan="5" class="sem-dados">Nenhum veículo cadastrado.</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</div>
""")


# ==========================================
# ROTAS E REGRAS DE NEGÓCIO (FLASK)
# ==========================================

@app.route('/')
def index():
    return redirect(url_for('listar_alugueis'))


@app.route('/clientes', methods=['GET', 'POST'])
def gerenciar_clientes():
    conexao = obter_conexao()
    cursor = conexao.cursor()

    if request.method == 'POST':
        name = request.form['nome']
        cpf = request.form['cpf']
        telefone = request.form['telefone']

        sql = "INSERT INTO cliente (nome, cpf, telefone, cnh) VALUES (%s, %s, %s, %s)"
        cursor.execute(sql, (name, cpf, telefone, "00000000000"))
        conexao.commit()
        conexao.close()
        return redirect(url_for('gerenciar_clientes'))

    cursor.execute("SELECT * FROM cliente")
    lista_clientes = cursor.fetchall()
    conexao.close()
    return render_template_string(HTML_CLIENTES, lista_clientes=lista_clientes)


@app.route('/clientes/deletar/<int:id>')
def deletar_cliente(id):
    conexao = obter_conexao()
    cursor = conexao.cursor()
    cursor.execute("DELETE FROM cliente WHERE id = %s", (id,))
    conexao.commit()
    conexao.close()
    return redirect(url_for('gerenciar_clientes'))


@app.route('/veiculos/alterar', methods=['GET', 'POST'])
def gerenciar_veiculos():
    conexao = obter_conexao()
    cursor = conexao.cursor()

    if request.method == 'POST':
        marca = request.form['marca']
        modelo = request.form['modelo']
        placa = request.form['placa']

        sql = "INSERT INTO veiculo (marca, modelo, placa) VALUES (%s, %s, %s)"
        cursor.execute(sql, (marca, modelo, placa))
        conexao.commit()
        conexao.close()
        return redirect(url_for('gerenciar_veiculos'))

    cursor.execute("SELECT * FROM veiculo")
    lista_veiculos = cursor.fetchall()
    conexao.close()
    return render_template_string(HTML_VEICULOS, veiculos=lista_veiculos)


@app.route('/veiculos/deletar/<int:id>')
def deletar_veiculo(id):
    conexao = obter_conexao()
    cursor = conexao.cursor()
    cursor.execute("DELETE FROM veiculo WHERE id = %s", (id,))
    conexao.commit()
    conexao.close()
    return redirect(url_for('gerenciar_veiculos'))


@app.route('/alugueis', methods=['GET', 'POST'])
def listar_alugueis():
    conexao = obter_conexao()
    cursor = conexao.cursor()

    if request.method == 'POST':
        cliente_id = request.form['cliente_id']
        veiculo_id = request.form['veiculo_id']
        data_retirada = request.form['data_retirada']

        sql = "INSERT INTO aluguel (cliente_id, veiculo_id, data_retirada, data_devolucao) VALUES (%s, %s, %s, %s)"
        cursor.execute(sql, (cliente_id, veiculo_id, data_retirada, data_retirada))
        conexao.commit()
        conexao.close()
        return redirect(url_for('listar_alugueis'))

    query = """
        SELECT aluguel.id, cliente.nome AS nome_cliente, veiculo.modelo AS modelo_veiculo, aluguel.data_retirada 
        FROM aluguel 
        JOIN cliente ON aluguel.cliente_id = cliente.id 
        JOIN veiculo ON aluguel.veiculo_id = veiculo.id
    """
    cursor.execute(query)
    lista_alugueis = cursor.fetchall()

    cursor.execute("SELECT id, nome FROM cliente")
    clientes = cursor.fetchall()

    cursor.execute("SELECT id, modelo, placa FROM veiculo")
    veiculos = cursor.fetchall()
    conexao.close()

    return render_template_string(HTML_ALUGUEIS, alugueis=lista_alugueis, clientes=clientes, veiculos=veiculos)


@app.route('/alugueis/deletar/<int:id>')
def deletar_aluguel(id):
    conexao = obter_conexao()
    cursor = conexao.cursor()
    cursor.execute("DELETE FROM aluguel WHERE id = %s", (id,))
    conexao.commit()
    conexao.close()
    return redirect(url_for('listar_alugueis'))


if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)