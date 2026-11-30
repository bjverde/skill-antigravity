<?php
use Adianti\Control\TPage;
use Adianti\Control\TAction;
use Adianti\Control\TWindow;
use Adianti\Widget\Form\TForm;
use Adianti\Widget\Form\TLabel;
use Adianti\Widget\Form\TEntry;
use Adianti\Widget\Form\TNumeric;
use Adianti\Widget\Form\TDate;
use Adianti\Widget\Form\TText;
use Adianti\Widget\Form\THidden;
use Adianti\Widget\Form\TButton;
use Adianti\Widget\Datagrid\TDataGrid;
use Adianti\Widget\Datagrid\TDataGridColumn;
use Adianti\Widget\Datagrid\TDataGridAction;
use Adianti\Widget\Container\TPanelGroup;
use Adianti\Widget\Dialog\TMessage;
use Adianti\Validator\TRequiredValidator;
use Adianti\Wrapper\BootstrapFormBuilder;
use Adianti\Wrapper\BootstrapDatagridWrapper;
use Adianti\Database\TTransaction;

/**
 * SaleFormExample - Exemplo Completo de Mestre-Detalhe no Adianti 8.7+
 * 
 * Implementa o padrão oficial de Mestre-Detalhe com:
 * 1. Formulário principal (Venda / Cabeçalho)
 * 2. Campos de entrada de itens (com autocompletar e recálculo)
 * 3. TDataGrid temporária com generateHiddenFields()
 * 4. Ações de edição e exclusão de itens na memória da tela (via uniqid)
 * 5. Gravação atômica transacional no onSave()
 */
class SaleFormExample extends TPage
{
    protected $form;
    protected $item_list;

    public function __construct()
    {
        parent::__construct();

        // 1. Cria o formulário mestre
        $this->form = new BootstrapFormBuilder('form_Sale');
        $this->form->setFormTitle('Pedido de Venda (Mestre-Detalhe)');
        $this->form->setProperty('style', 'margin-bottom:0');

        // 2. Campos do Registro Mestre (Cabeçalho)
        $id          = new TEntry('id');
        $dt_venda    = new TDate('dt_venda');
        $cliente_id  = new TDBUniqueSearch('cliente_id', 'gestaocd', 'Cliente', 'id', 'nome');
        $obs         = new TText('obs');
        $total_geral = new TNumeric('total_geral', 2, ',', '.', true);

        $id->setEditable(false);
        $total_geral->setEditable(false);
        $dt_venda->setMask('dd/mm/yyyy');
        $dt_venda->setDatabaseMask('yyyy-mm-dd');
        $cliente_id->setMinLength(1);
        $obs->setSize('100%', 60);

        // Validações do cabeçalho
        $dt_venda->addValidation('Data da Venda', new TRequiredValidator);
        $cliente_id->addValidation('Cliente', new TRequiredValidator);

        // 3. Campos de Entrada do Item (Detalhe)
        $item_uniqid     = new THidden('item_uniqid');
        $item_id         = new THidden('item_id');
        $item_produto_id = new TDBUniqueSearch('item_produto_id', 'gestaocd', 'Produto', 'id', 'descricao');
        $item_preco      = new TNumeric('item_preco', 2, ',', '.', true);
        $item_qtd        = new TNumeric('item_qtd', 2, ',', '.', true);
        $item_desconto   = new TNumeric('item_desconto', 2, ',', '.', true);

        $item_produto_id->setMinLength(1);
        $item_produto_id->setSize('100%');
        $item_preco->setSize('100%');
        $item_qtd->setSize('100%');
        $item_desconto->setSize('100%');

        // Ação ao selecionar o produto: busca preço automaticamente
        $item_produto_id->setChangeAction(new TAction([$this, 'onProductChange']));

        // 4. Monta Seção Mestre no Formulário
        $this->form->addFields([new TLabel('Código')], [$id], [new TLabel('Data (*)', '#FF0000')], [$dt_venda]);
        $this->form->addFields([new TLabel('Cliente (*)', '#FF0000')], [$cliente_id]);
        $this->form->addFields([new TLabel('Observações')], [$obs]);

        // Divisória visual para os Detalhes
        $this->form->addContent(['<h5 class="text-primary mt-3"><i class="fa fa-shopping-cart"></i> Itens da Venda</h5><hr style="margin:5px 0 15px 0">']);

        // Campos ocultos do item em edição
        $this->form->addFields([$item_uniqid], [$item_id]);

        // Campos de inclusão do item
        $this->form->addFields(
            [new TLabel('Produto (*)', '#FF0000')], [$item_produto_id],
            [new TLabel('Quantidade (*)', '#FF0000')], [$item_qtd]
        );
        $this->form->addFields(
            [new TLabel('Preço Unitário (*)', '#FF0000')], [$item_preco],
            [new TLabel('Desconto')], [$item_desconto]
        );

        // Botão para adicionar/atualizar item na grade
        $btn_add = TButton::create('btn_add_item', [$this, 'onItemAdd'], 'Adicionar Item', 'fa:plus-circle green');
        $btn_add->getAction()->setParameter('static', '1');
        $this->form->addFields([], [$btn_add]);

        // 5. Criação da DataGrid de Detalhes
        $this->item_list = new BootstrapDatagridWrapper(new TDataGrid);
        $this->item_list->setHeight(180);
        $this->item_list->makeScrollable();
        $this->item_list->setId('items_list');
        $this->item_list->generateHiddenFields(); // OBRIGATÓRIO: gera inputs hidden vetoriais para postagem
        $this->item_list->style = "width:100%; margin-bottom:10px";

        // Colunas da grade
        $col_uniq     = new TDataGridColumn('uniqid', 'Uniqid', 'center', '5%');
        $col_id       = new TDataGridColumn('id', 'ID', 'center', '5%');
        $col_pid      = new TDataGridColumn('produto_id', 'Cód. Prod', 'center', '10%');
        $col_descr    = new TDataGridColumn('produto_descricao', 'Descrição do Produto', 'left', '35%');
        $col_qtd      = new TDataGridColumn('quantidade', 'Qtd', 'center', '10%');
        $col_preco    = new TDataGridColumn('preco_unitario', 'Preço Unit.', 'right', '12%');
        $col_desconto = new TDataGridColumn('desconto', 'Desconto', 'right', '10%');
        $col_subtotal = new TDataGridColumn('={quantidade} * ( {preco_unitario} - {desconto} )', 'Subtotal', 'right', '13%');

        // Formatação monetária
        $col_preco->setTransformer(fn($val) => 'R$ ' . number_format((float)$val, 2, ',', '.'));
        $col_desconto->setTransformer(fn($val) => 'R$ ' . number_format((float)$val, 2, ',', '.'));
        $col_subtotal->setTransformer(fn($val) => 'R$ ' . number_format((float)$val, 2, ',', '.'));

        // Oculta colunas de controle interno
        $col_uniq->setVisibility(false);
        $col_id->setVisibility(false);
        $col_pid->setVisibility(false);

        $this->item_list->addColumn($col_uniq);
        $this->item_list->addColumn($col_id);
        $this->item_list->addColumn($col_pid);
        $this->item_list->addColumn($col_descr);
        $this->item_list->addColumn($col_qtd);
        $this->item_list->addColumn($col_preco);
        $this->item_list->addColumn($col_desconto);
        $this->item_list->addColumn($col_subtotal);

        // Ações de linha na DataGrid de detalhe
        $act_edit = new TDataGridAction([$this, 'onItemEdit']);
        $act_edit->setFields(['uniqid', '*']);
        $this->item_list->addAction($act_edit, 'Editar', 'fa:edit blue');

        $act_del = new TDataGridAction([$this, 'onItemDelete']);
        $act_del->setField('uniqid');
        $this->item_list->addAction($act_del, 'Excluir', 'fa:trash red');

        $this->item_list->createModel();

        // Painel para acomodar a grade
        $panel_grid = new TPanelGroup;
        $panel_grid->add($this->item_list);
        $panel_grid->getBody()->style = 'overflow-x:auto; padding:0';
        $this->form->addContent([$panel_grid]);

        // Campo de total geral do pedido
        $this->form->addFields([], [], [new TLabel('<b>Total Geral:</b>')], [$total_geral]);

        // 6. Botões de Ação do Formulário Mestre
        $this->form->addAction('Salvar Pedido', new TAction([$this, 'onSave'], ['static' => '1']), 'fa:save green');
        $this->form->addAction('Limpar', new TAction([$this, 'onClear']), 'fa:eraser red');

        parent::add($this->form);
    }

    /**
     * Autocompleta o preço de venda quando o produto é selecionado
     */
    public static function onProductChange($params)
    {
        if (!empty($params['item_produto_id'])) {
            try {
                TTransaction::open('gestaocd');
                $produto = new Produto($params['item_produto_id']);
                
                $data = new stdClass;
                $data->item_preco = number_format((float)$produto->preco_venda, 2, ',', '.');
                $data->item_desconto = '0,00';
                $data->item_qtd = '1,00';
                
                TForm::sendData('form_Sale', $data);
                TTransaction::close();
            } catch (Exception $e) {
                TTransaction::rollback();
            }
        }
    }

    /**
     * Adiciona ou atualiza uma linha na grade temporária
     */
    public function onItemAdd($param)
    {
        try {
            $data = $this->form->getData();

            if (empty($data->item_produto_id)) {
                throw new Exception('Selecione um produto.');
            }
            if (empty($data->item_qtd) || (float)str_replace(',', '.', str_replace('.', '', $data->item_qtd)) <= 0) {
                throw new Exception('Informe uma quantidade válida.');
            }

            TTransaction::open('gestaocd');
            $produto = new Produto($data->item_produto_id);
            TTransaction::close();

            $uniqid   = !empty($data->item_uniqid) ? $data->item_uniqid : uniqid();
            $preco    = (float)str_replace(',', '.', str_replace('.', '', $data->item_preco));
            $qtd      = (float)str_replace(',', '.', str_replace('.', '', $data->item_qtd));
            $desconto = (float)str_replace(',', '.', str_replace('.', '', $data->item_desconto ?? '0'));

            $grid_data = [
                'uniqid'            => $uniqid,
                'id'                => $data->item_id,
                'produto_id'        => $data->item_produto_id,
                'produto_descricao' => $produto->descricao,
                'quantidade'        => $qtd,
                'preco_unitario'    => $preco,
                'desconto'          => $desconto
            ];

            // Renderiza e insere/substitui na grade
            $row = $this->item_list->addItem((object)$grid_data);
            $row->id = $uniqid;
            TDataGrid::replaceRowById('items_list', $uniqid, $row);

            // Limpa campos do item e recalcula total
            $cleanData = new stdClass;
            $cleanData->item_uniqid     = '';
            $cleanData->item_id         = '';
            $cleanData->item_produto_id = '';
            $cleanData->item_qtd        = '';
            $cleanData->item_preco      = '';
            $cleanData->item_desconto   = '';

            // Recalcula total dos itens postados
            $this->recalcularTotal($param, $grid_data, $cleanData);

            TForm::sendData('form_Sale', $cleanData, false, false);
        } catch (Exception $e) {
            new TMessage('error', $e->getMessage());
        }
    }

    /**
     * Carrega os dados da linha clicada de volta para os campos de entrada do item
     */
    public static function onItemEdit($param)
    {
        $data = new stdClass;
        $data->item_uniqid     = $param['uniqid'];
        $data->item_id         = $param['id'] ?? '';
        $data->item_produto_id = $param['produto_id'];
        $data->item_qtd        = number_format((float)$param['quantidade'], 2, ',', '.');
        $data->item_preco      = number_format((float)$param['preco_unitario'], 2, ',', '.');
        $data->item_desconto   = number_format((float)$param['desconto'], 2, ',', '.');

        TForm::sendData('form_Sale', $data, false, false);
    }

    /**
     * Remove a linha da grade e limpa os campos de entrada
     */
    public static function onItemDelete($param)
    {
        $cleanData = new stdClass;
        $cleanData->item_uniqid     = '';
        $cleanData->item_id         = '';
        $cleanData->item_produto_id = '';
        $cleanData->item_qtd        = '';
        $cleanData->item_preco      = '';
        $cleanData->item_desconto   = '';

        TForm::sendData('form_Sale', $cleanData, false, false);
        TDataGrid::removeRowById('items_list', $param['uniqid']);
    }

    /**
     * Carrega a Venda e seus Itens para edição
     */
    public function onEdit($param)
    {
        try {
            if (isset($param['key'])) {
                TTransaction::open('gestaocd');
                $venda = new Venda($param['key']);
                $itens = VendaItem::where('venda_id', '=', $venda->id)->load();

                foreach ($itens as $item) {
                    $item->uniqid = uniqid();
                    $item->produto_descricao = $item->produto->descricao ?? 'N/D';
                    $row = $this->item_list->addItem($item);
                    $row->id = $item->uniqid;
                }

                $this->form->setData($venda);
                TTransaction::close();
            } else {
                $this->form->clear();
            }
        } catch (Exception $e) {
            new TMessage('error', $e->getMessage());
            TTransaction::rollback();
        }
    }

    /**
     * Gravação Atômica Transacional (Cabeçalho + Itens)
     */
    public function onSave()
    {
        try {
            TTransaction::open('gestaocd');

            $data = $this->form->getData();
            $this->form->validate();

            // 1. Salva o cabeçalho
            $venda = new Venda;
            $venda->fromArray((array)$data);
            $venda->store();

            // 2. Remove itens antigos (abordagem segura para sincronização)
            VendaItem::where('venda_id', '=', $venda->id)->delete();

            // 3. Lê os campos vetoriais gerados por generateHiddenFields()
            $totalGeral = 0;
            if (!empty($_POST['items_list_produto_id'])) {
                foreach ($_POST['items_list_produto_id'] as $key => $produto_id) {
                    $item = new VendaItem;
                    $item->venda_id       = $venda->id;
                    $item->produto_id     = $produto_id;
                    $item->quantidade     = (float)$_POST['items_list_quantidade'][$key];
                    $item->preco_unitario = (float)$_POST['items_list_preco_unitario'][$key];
                    $item->desconto       = (float)$_POST['items_list_desconto'][$key];
                    $item->subtotal       = $item->quantidade * ($item->preco_unitario - $item->desconto);
                    $item->store();

                    $totalGeral += $item->subtotal;
                }
            }

            // 4. Atualiza o total consolidado no cabeçalho
            $venda->total_geral = $totalGeral;
            $venda->store();

            // Atualiza o ID na tela
            TForm::sendData('form_Sale', (object)['id' => $venda->id, 'total_geral' => number_format($totalGeral, 2, ',', '.')]);

            TTransaction::close();
            new TMessage('info', 'Pedido de venda salvo com sucesso!');
        } catch (Exception $e) {
            TTransaction::rollback();
            $this->form->setData($this->form->getData());
            new TMessage('error', $e->getMessage());
        }
    }

    /**
     * Limpa o formulário e a grade
     */
    public function onClear($param)
    {
        $this->form->clear();
    }

    /**
     * Auxiliar de cálculo do total
     */
    private function recalcularTotal($param, $newItem, &$cleanData)
    {
        $total = 0;
        if (!empty($param['items_list_produto_id'])) {
            foreach ($param['items_list_produto_id'] as $k => $pid) {
                if (($param['items_list_uniqid'][$k] ?? '') !== $newItem['uniqid']) {
                    $q = (float)($param['items_list_quantidade'][$k] ?? 0);
                    $p = (float)($param['items_list_preco_unitario'][$k] ?? 0);
                    $d = (float)($param['items_list_desconto'][$k] ?? 0);
                    $total += $q * ($p - $d);
                }
            }
        }
        $total += $newItem['quantidade'] * ($newItem['preco_unitario'] - $newItem['desconto']);
        $cleanData->total_geral = number_format($total, 2, ',', '.');
    }
}
