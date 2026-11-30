---
name: Adianti Report Generator
description: Guia completo para geração de relatórios no Adianti Framework 8.7+ (TTableWriter multiformato PDF/HTML/XLS/RTF, relatórios sobre consultas SQL e Views, faturas, ordens de serviço e conversão de templates HTML para PDF via Dompdf). TRIGGER: report, relatorio, relatorios, TTableWriter, TTableWriterPDF, TTableWriterHTML, TTableWriterXLS, TTableWriterRTF, BTableWriterHtmlPDF, Dompdf, THtmlRenderer, fatura, invoice, openFile, addStyle, setHeaderCallback, setFooterCallback, addRow, addCell, TDatabase::getData, view_sales, relatorio tabular, exportar relatorio, impressao pdf.
---

# 📊 Adianti Report Generator

> [!NOTE]
> **Atualizado e projetado para o Adianti Framework 8.7 em diante.**
> Este guia padroniza a criação de relatórios no Adianti Framework e FormDin 5, cobrindo os dois principais paradigmas: **(1) Relatórios Tabulares Multiformato** (`TTableWriter` para PDF, HTML, XLS e RTF) e **(2) Documentos Livres e Faturas** (`THtmlRenderer` + `Dompdf` para layouts customizados com quebras de página e CSS de impressão).

---

## 📚 Referências e Exemplos Sob Demanda

| Recurso | Descrição |
| :--- | :--- |
| [**`tabular_reports_guide.md`**](./references/tabular_reports_guide.md) | Guia completo da biblioteca `TTableWriter`, paleta de estilos corporativa, cabeçalhos/rodapés repetíveis, quebras de grupo com subtotais e integração com `TDatabase::getData`. |
| [**`html_pdf_invoice_guide.md`**](./references/html_pdf_invoice_guide.md) | Criação de faturas, recibos e ordens de serviço com templates HTML desacoplados (`invoice.html`), folha de estilos de impressão (`styles-print.html`), conversão com `Dompdf` e exibição em `TWindow`. |
| [**`TabularCustomerReport.php`**](./examples/TabularCustomerReport.php) | Código PHP funcional e pronto para uso de um relatório tabular com filtros dinâmicos, rádio de formatos (PDF/XLS/HTML/RTF), linhas zebradas e totalizadores. |

---

## 🏛️ 1. Os 4 Pilares de Relatórios no Adianti Framework

O framework oferece quatro abordagens complementares de acordo com a complexidade dos dados e do layout:

| Pilar | Mecanismo | Quando Usar | Vantagens | Capítulo do Livro |
| :--- | :--- | :--- | :--- | :--- |
| **1. Tabular Multiformato** | `TTableWriterPDF/HTML/XLS/RTF` | Listagens analíticas, cadastros de clientes, estoque, relatórios operacionais | Escreve uma única vez e gera simultaneamente para PDF, Excel, HTML e Word | **Cap. 4.10.1** (L7720–L7956) |
| **2. Consulta SQL Manual** | `TDatabase::getData()` | Agregações massivas, subconsultas pesadas ou funções de data/hora do SGBD | Alta performance; usa prepared statements `:param` seguros | **Cap. 4.10.2** (L7957–L8165) |
| **3. Relatório sobre View SQL** | `TRecord` sobre `VIEW` do banco | Relatórios analíticos frequentes com múltiplos `JOIN`s | Encapsula a complexidade no banco; código PHP 100% orientado a objetos | **Cap. 4.10.3** (L8166–L8240) |
| **4. Documento Livre / Fatura** | `THtmlRenderer` + `Dompdf` | Faturas, recibos, pedidos de venda, laudos, contratos e certificados | Liberdade total de design com HTML/CSS, gráficos embutidos e tabelas aninhadas | **Cap. 4.10.4 / 4.10.5** (L8241–L8525) |

---

## 🏗️ 2. Padrão Canônico: Relatório Tabular Multiformato (`TTableWriter`)

### 2.1. Formulário de Filtros com Seleção de Formato

O relatório inicia com um formulário `BootstrapFormBuilder` contendo os critérios de busca e a escolha do formato (`TRadioGroup` com botões):

```php
// app/control/relatorios/ClienteReport.php
$this->form = new BootstrapFormBuilder('form_ClienteReport');
$this->form->setFormTitle('Relatório de Clientes');

$nome        = new TEntry('nome');
$cidade_id   = new TDBUniqueSearch('cidade_id', 'erpcertificadodigital', 'Cidade', 'id', 'nome');
$output_type = new TRadioGroup('output_type');

$output_type->addItems([
    'pdf'  => 'PDF (A4)',
    'html' => 'HTML',
    'xls'  => 'Excel (XLS)',
    'rtf'  => 'Word (RTF)'
]);
$output_type->setValue('pdf');
$output_type->setLayout('horizontal');
$output_type->setUseButton();

$this->form->addFields([new TLabel('Cliente')], [$nome]);
$this->form->addFields([new TLabel('Cidade')], [$cidade_id]);
$this->form->addFields([new TLabel('Formato de Saída')], [$output_type]);

$this->form->addAction('Gerar Relatório', new TAction([$this, 'onGenerate']), 'fa:download blue');
```

### 2.2. O Método `onGenerate`: Writers, Estilos e Callbacks

O método instancia a classe correta conforme a opção escolhida, mantendo o restante do código idêntico:

```php
public function onGenerate($param)
{
    try {
        $data = $this->form->getData();
        $this->form->setData($data);

        TTransaction::open('erpcertificadodigital');

        // 1. Filtragem com TRepository e TCriteria (adianti_persistence)
        $repository = new TRepository('Pessoa');
        $criteria   = new TCriteria;
        if (!empty($data->nome)) {
            $criteria->add(new TFilter('nome', 'like', "%{$data->nome}%"));
        }
        $clientes = $repository->load($criteria);

        if ($clientes) {
            $widths = [40, 200, 140, 100, 80]; // Largura proporcional das colunas
            $format = $data->output_type ?? 'pdf';

            // 2. Instanciação da classe Writer correspondente
            switch ($format) {
                case 'html': $tr = new TTableWriterHTML($widths); break;
                case 'xls':  $tr = new TTableWriterXLS($widths); break;
                case 'rtf':  $tr = new TTableWriterRTF($widths, 'P', 'A4'); break;
                case 'pdf':
                default:     $tr = new TTableWriterPDF($widths, 'P', 'A4'); break; // 'P' retrato, 'L' paisagem
            }

            // 3. Estilos declarativos
            $tr->addStyle('title',  'Helvetica', '10', 'B',  '#ffffff', '#2c3e50'); // Cabeçalho de colunas
            $tr->addStyle('datap',  'Arial',     '9',  '',   '#000000', '#f8f9fa'); // Linha par (zebrado)
            $tr->addStyle('datai',  'Arial',     '9',  '',   '#000000', '#ffffff'); // Linha ímpar
            $tr->addStyle('header', 'Helvetica', '14', 'B',  '#2c3e50', '#eaeded'); // Título geral
            $tr->addStyle('footer', 'Helvetica', '8',  'I',  '#7f8c8d', '#f8f9fa'); // Rodapé
            $tr->addStyle('total',  'Helvetica', '9',  'B',  '#000000', '#d5dbdb'); // Totalizador

            // 4. Cabeçalho de Página (repete no topo de cada página em PDF/RTF)
            $tr->setHeaderCallback(function($table) {
                $table->addRow();
                $table->addCell('Relatório Geral de Clientes', 'center', 'header', 5);
                $table->addRow();
                $table->addCell('Cód.',      'center', 'title');
                $table->addCell('Nome',      'left',   'title');
                $table->addCell('E-mail',    'left',   'title');
                $table->addCell('Telefone',  'center', 'title');
                $table->addCell('Data Cad.', 'center', 'title');
            });

            // 5. Rodapé de Página (repete no fim de cada página em PDF/RTF)
            $tr->setFooterCallback(function($table) {
                $table->addRow();
                $table->addCell('Emitido em: ' . date('d/m/Y H:i:s'), 'right', 'footer', 5);
            });

            // 6. Linhas de dados com alternância de cores (Zebrado)
            $colour = false;
            foreach ($clientes as $c) {
                $style = $colour ? 'datap' : 'datai';
                $tr->addRow();
                $tr->addCell($c->id,       'center', $style);
                $tr->addCell($c->nome,     'left',   $style);
                $tr->addCell($c->email,    'left',   $style);
                $tr->addCell($c->telefone, 'center', $style);
                $tr->addCell(TDate::date2br($c->dt_include), 'center', $style);
                $colour = !$colour;
            }

            // 7. Gravação e Abertura
            $file = "report_" . uniqid() . ".{$format}";
            $output = "app/output/{$file}";
            $tr->save($output);
            parent::openFile($output); // Abre no navegador ou inicia download

            new TMessage('info', 'Relatório gerado com sucesso!');
        } else {
            new TMessage('warning', 'Nenhum registro encontrado.');
        }

        TTransaction::close();
    } catch (Exception $e) {
        new TMessage('error', $e->getMessage());
        TTransaction::rollback();
    }
}
```

---

## ⚡ 3. Relatórios sobre Consultas Manuais (`TDatabase::getData`)

Para relatórios que exigem agregações ou junções pesadas:

```php
$source = TTransaction::open('erpcertificadodigital');

$query = "
    SELECT c.id, c.nome, cid.nome as cidade_nome, COUNT(v.id) as qtd_pedidos, SUM(v.valor_total) as total
    FROM cliente c
    INNER JOIN cidade cid ON cid.id = c.cidade_id
    LEFT JOIN venda v ON v.cliente_id = c.id
    WHERE c.cidade_id = :cidade_id
    GROUP BY c.id, c.nome, cid.nome
    ORDER BY total DESC
";

// Execução segura com prepared statement
$rows = TDatabase::getData($source, $query, null, ['cidade_id' => $data->cidade_id]);

if ($rows) {
    // Alimenta o TTableWriter iterando sobre a matriz $rows
    foreach ($rows as $row) {
        $tr->addRow();
        $tr->addCell($row['id'],          'center', $style);
        $tr->addCell($row['nome'],        'left',   $style);
        $tr->addCell($row['cidade_nome'], 'left',   $style);
        $tr->addCell($row['qtd_pedidos'], 'center', $style);
        $tr->addCell('R$ ' . number_format($row['total'], 2, ',', '.'), 'right', $style);
    }
}
TTransaction::close();
```

---

## 🗃️ 4. Relatórios sobre Views SQL (`TRecord`)

A melhor prática recomendada pelo autor para relatórios complexos é **criar uma View no banco de dados** e mapear um `TRecord` sobre ela:

1. **Criar a View**:
   ```sql
   CREATE VIEW view_vendas_resumo AS
   SELECT v.id, v.dt_venda, c.nome as cliente_nome, v.valor_total, v.status
   FROM venda v
   INNER JOIN cliente c ON c.id = v.cliente_id;
   ```
2. **Definir a Model**:
   ```php
   class ViewVendasResumo extends TRecord {
       const TABLENAME = 'view_vendas_resumo';
       const PRIMARYKEY = 'id';
       const IDPOLICY = 'max'; // Views são somente leitura
   }
   ```
3. **No Relatório**: use `TRepository('ViewVendasResumo')` com `TCriteria` tipada normalmente, sem nenhum SQL espalhado no controlador.

---

## 📑 5. Relatórios Livres, Faturas e Recibos (`THtmlRenderer` + `Dompdf`)

Para documentos com cabeçalho corporativo, logomarca, caixas de informação e itens repetíveis:

```php
// 1. Carrega o template HTML e injeta dados
$html = new THtmlRenderer('app/resources/invoice.html');
$replace = [
    'invoice' => $venda,
    'cliente' => $venda->cliente,
    'items'   => $itensFormatados // Matriz de subitens repetíveis
];
$html->enableSection('main', $replace);

// 2. Concatena estilos de impressão
$contents = file_get_contents('app/resources/styles-print.html') . $html->getContents();

// 3. Renderiza via Dompdf
$dompdf = new \Dompdf\Dompdf(['isRemoteEnabled' => true]);
$dompdf->loadHtml($contents);
$dompdf->setPaper('A4', 'portrait');
$dompdf->render();

// 4. Salva e abre em janela modal TWindow
$file = "app/output/invoice_{$venda->id}.pdf";
file_put_contents($file, $dompdf->output());

$window = TWindow::create("Fatura #{$venda->id}", 0.85, 0.90);
$object = new TElement('object');
$object->data = $file;
$object->type = 'application/pdf';
$object->style = "width: 100%; height:calc(100% - 10px)";
$window->add($object);
$window->show();
```

---

## 🔗 Integração com Outras Skills

- [**`adianti-form`**](../adianti-form/SKILL.md): Criação dos formulários de parâmetros e filtros (`BootstrapFormBuilder`).
- [**`adianti-datagrid`**](../adianti-datagrid/SKILL.md): Botões de exportação rápida na própria DataGrid via `exportAsPDF()` / `exportAsCSV()`.
- [**`adianti_persistence`**](../adianti_persistence/SKILL.md): Montagem de filtros com `TCriteria` / `TFilter` e queries nativas com `TDatabase::getData()`.
- [**`adianti-form-field-style`**](../adianti-form-field-style/SKILL.md): Padronização do estilo dos campos de filtro (FormDin default vs Adianti sob demanda).

---

## 🏁 Checklist de Implementação de Relatórios

- [ ] **Seleção de formato**: Incluiu o seletor `output_type` (PDF, HTML, XLS, RTF)?
- [ ] **Larguras proporcionais**: Definiu o array `$widths` somando uma proporção condizente com a largura da folha?
- [ ] **Orientação da folha**: Para relatórios com mais de 6 colunas, configurou `'L'` (Landscape/Paisagem) no construtor do `TTableWriterPDF`?
- [ ] **Callbacks de repetição**: Utilizou `setHeaderCallback` e `setFooterCallback` para cabeçalhos e rodapés repetíveis em todas as páginas?
- [ ] **Zebrado e contraste**: Aplicou alternância de cores nas linhas de dados (`$colour ? 'datap' : 'datai'`)?
- [ ] **Segurança de transação**: Envelopou consultas em `TTransaction::open()` com `close()` e `rollback()` no `catch`?
- [ ] **Saída de arquivo**: Gravou em `app/output/` com nome único (`uniqid()`) e chamou `parent::openFile($output)`?
