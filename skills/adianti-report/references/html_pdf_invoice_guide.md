# Guia de Relatórios Livres, Faturas e Conversão HTML para PDF com Dompdf

Quando o formato tabular rígido em colunas não atende às necessidades de design (como em **faturas, pedidos de venda, ordens de serviço, recibos, carnês, laudos técnicos, contratos e propostas comerciais**), o Adianti Framework recomenda o uso de **Templates HTML desacoplados (`THtmlRenderer`)** convertidos para **PDF via `Dompdf`**.

---

## 🏗️ 1. Arquitetura da Solução

```mermaid
flowchart LR
    TPL["Template HTML (app/resources/doc.html)"] --> RND["THtmlRenderer (enableSection)"]
    CSS["Estilos de Impressão (styles-print.html)"] --> RND
    DATA["Dados do Banco (TRecord / Query)"] --> RND
    RND --> DOM["Dompdf (render)"]
    DOM --> OUT["Arquivo PDF (app/output/*.pdf)"]
    OUT --> MODAL["Visualização em TWindow / Download"]
```

---

## 📄 2. Estrutura do Template HTML (`app/resources/invoice.html`)

O template utiliza marcações de seção que permitem repetições automáticas de listas (como itens de pedido):

```html
<!--[main]-->
<div class="invoice-container">
    <div class="row header">
        <div class="col-xs-6">
            <h2>Fatura #{{invoice->id}}</h2>
            <p><strong>Emissão:</strong> date_format({{invoice->data}}, 'd/m/Y')</p>
        </div>
        <div class="col-xs-6 text-right">
            <h3>{{empresa->razao_social}}</h3>
            <p>CNPJ: {{empresa->cnpj}}</p>
        </div>
    </div>

    <hr>

    <div class="row client-info">
        <div class="col-xs-6">
            <strong>Faturado para:</strong><br>
            {{cliente->nome}}<br>
            {{cliente->endereco}}, {{cliente->numero}}<br>
            {{cliente->cidade}} - {{cliente->uf}}<br>
            CPF/CNPJ: {{cliente->documento}}
        </div>
    </div>

    <br>

    <table class="table table-striped table-bordered">
        <thead>
            <tr>
                <th width="10%">Cód.</th>
                <th width="45%">Descrição</th>
                <th width="15%" class="text-center">Qtd</th>
                <th width="15%" class="text-right">Unitário</th>
                <th width="15%" class="text-right">Total</th>
            </tr>
        </thead>
        <tbody>
            <!--[items]-->
            <tr>
                <td>{{codigo}}</td>
                <td>{{descricao}}</td>
                <td class="text-center">{{quantidade}}</td>
                <td class="text-right">R$ number_format({{preco}}, 2, ',', '.')</td>
                <td class="text-right">R$ number_format({{subtotal}}, 2, ',', '.')</td>
            </tr>
            <!--[/items]-->
        </tbody>
    </table>

    <div class="row total-box">
        <div class="col-xs-6">
            <p><strong>Forma de Pagamento:</strong> {{invoice->forma_pagamento}}</p>
        </div>
        <div class="col-xs-6 text-right">
            <h4>Total Geral: R$ number_format({{invoice->valor_total}}, 2, ',', '.')</h4>
        </div>
    </div>
</div>
<!--[/main]-->
```

---

## 🎨 3. Folha de Estilos de Impressão (`app/resources/styles-print.html`)

Para garantir que o Dompdf quebre as páginas sem cortar tabelas e renderize bordas e fontes nítidas:

```html
<style>
    @page {
        margin: 12mm 10mm 15mm 10mm;
        size: A4 portrait;
    }
    body {
        font-family: 'Helvetica', 'Arial', sans-serif;
        font-size: 11px;
        color: #333333;
        line-height: 1.4;
    }
    .table {
        width: 100%;
        border-collapse: collapse;
        margin-bottom: 15px;
    }
    .table th, .table td {
        border: 1px solid #dddddd;
        padding: 6px 8px;
        font-size: 10px;
    }
    .table th {
        background-color: #f2f4f4;
        font-weight: bold;
    }
    .table-striped tbody tr:nth-of-type(odd) {
        background-color: #fafafa;
    }
    .text-center { text-align: center; }
    .text-right { text-align: right; }
    .text-left { text-align: left; }
    
    /* Previne que uma linha da tabela seja cortada ao meio na quebra de página */
    tr {
        page-break-inside: avoid;
    }
    .header, .client-info, .total-box {
        page-break-inside: avoid;
    }
</style>
```

---

## 💻 4. Controlador PHP para Renderização e Conversão

```php
<?php
use Adianti\Control\TPage;
use Adianti\Control\TWindow;
use Adianti\Widget\Base\TElement;
use Adianti\Widget\Template\THtmlRenderer;
use Adianti\Widget\Dialog\TMessage;

class InvoiceDocumentView extends TPage
{
    public function onGeneratePDF($param)
    {
        try {
            $id = $param['key'] ?? null;
            if (!$id) {
                throw new Exception('Identificador do pedido não informado.');
            }

            TTransaction::open('erpcertificadodigital');
            $venda = new Venda($id);
            $itens = VendaItem::where('venda_id', '=', $venda->id)->load();

            // 1. Carrega o template
            $html = new THtmlRenderer('app/resources/invoice.html');

            // 2. Prepara substituições
            $replace = [];
            $replace['invoice'] = $venda;
            $replace['cliente'] = $venda->cliente;
            $replace['empresa'] = (object)[
                'razao_social' => 'Minha Empresa Certificadora Ltda',
                'cnpj'         => '12.345.678/0001-90'
            ];

            // 3. Monta a matriz de itens repetíveis
            $itensArray = [];
            foreach ($itens as $item) {
                $itensArray[] = [
                    'codigo'     => $item->produto_id,
                    'descricao'  => $item->produto->descricao ?? 'Item',
                    'quantidade' => $item->quantidade,
                    'preco'      => $item->preco_unitario,
                    'subtotal'   => $item->quantidade * $item->preco_unitario
                ];
            }
            $replace['items'] = $itensArray;

            // Ativa e processa o template com os dados
            $html->enableSection('main', $replace);
            $contents = $html->getContents();

            TTransaction::close();

            // 4. Concatena os estilos de impressão antes do HTML
            $cssPrint = file_get_contents('app/resources/styles-print.html');
            $finalHtml = $cssPrint . $contents;

            // 5. Converte para PDF via Dompdf
            $options = new \Dompdf\Options();
            $options->set('isRemoteEnabled', true); // Permite imagens externas/base64
            $options->set('defaultFont', 'Helvetica');

            $dompdf = new \Dompdf\Dompdf($options);
            $dompdf->loadHtml($finalHtml);
            $dompdf->setPaper('A4', 'portrait');
            $dompdf->render();

            // 6. Grava o PDF em app/output/
            $file = "invoice_{$venda->id}_" . uniqid() . ".pdf";
            $output = "app/output/{$file}";
            file_put_contents($output, $dompdf->output());

            // 7. Opção A: Exibir em Janela Modal (TWindow)
            $window = TWindow::create("Fatura #{$venda->id}", 0.85, 0.90);
            $object = new TElement('object');
            $object->data  = $output;
            $object->type  = 'application/pdf';
            $object->style = "width: 100%; height:calc(100% - 10px)";
            $window->add($object);
            $window->show();

            // Opção B: Download direto
            // parent::openFile($output);
        } catch (Exception $e) {
            new TMessage('error', $e->getMessage());
            TTransaction::rollback();
        }
    }
}
```
