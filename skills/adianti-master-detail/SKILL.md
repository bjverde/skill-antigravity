---
name: Adianti Master-Detail Form
description: Guia completo para formulários Mestre-Detalhe no Adianti Framework 8.7+ (vendas, pedidos, orçamentos, TDataGrid com generateHiddenFields, TFieldList para linhas dinâmicas, edição/exclusão de itens na tela, recálculo de totais e persistência atômica em transação). TRIGGER: mestre-detalhe, master-detail, master detail, mestre detalhe, itens de venda, itens de pedido, SaleForm, TFieldList, addDetail, composicao, subitens, grade de itens, sessao de itens, recalculo de totais, persistencia em cascata, atomicidade, rollback, sale_item, pedido de venda, orcamento, generateHiddenFields, replaceRowById, removeRowById.
---

# 🛒 Adianti Master-Detail Form

> [!NOTE]
> **Atualizado e projetado para o Adianti Framework 8.7 em diante.**
> Este guia padroniza a construção de formulários **Mestre-Detalhe** (como pedidos de venda, orçamentos, ordens de serviço, notas fiscais e contratos) no Adianti Framework 8.7+, cobrindo tanto o padrão canônico com **DataGrid temporária e campos ocultos vetoriais** quanto o padrão inline com **`TFieldList`**, garantindo consistência visual, cálculos em tempo real e integridade transacional no banco de dados.

---

## 🔗 Integração com Outras Skills do Ecossistema

Esta skill atua como orquestradora entre os três pilares de interface e a camada de dados:

| Skill Relacionada | Papel no Mestre-Detalhe |
| :--- | :--- |
| [**`adianti-form`**](../adianti-form/SKILL.md) | Construção do container principal (`BootstrapFormBuilder`), campos do registro mestre e campos de entrada de itens (com máscaras, validações e interações dinâmicas como `setChangeAction`). |
| [**`adianti-datagrid`**](../adianti-datagrid/SKILL.md) | Estruturação da grade de detalhes (`BootstrapDatagridWrapper`, `TDataGridColumn`, `setTransformer` monetário, rolagem com `makeScrollable` e ações de linha). |
| [**`adianti-form-field-style`**](../adianti-form-field-style/SKILL.md) | Padronização do estilo de declaração e layout dos campos (estilo **FormDin default** com `TFormDinLabelField` ou estilo **Adianti nativo** sob demanda). |
| [**`adianti_persistence`**](../adianti_persistence/SKILL.md) | Transações PDO atômicas (`TTransaction::open`, `close`, `rollback`), exclusão segura de itens prévios e composição de modelos (`addDetail`). |

---

## 📚 Referências e Exemplos Sob Demanda

| Recurso | Descrição |
| :--- | :--- |
| [**`master_detail_patterns.md`**](./references/master_detail_patterns.md) | Comparativo detalhado dos padrões de arquitetura (Padrão A com DataGrid vs Padrão B com `TFieldList` vs Composição no Model). |
| [**`SaleFormExample.php`**](./examples/SaleFormExample.php) | Código PHP funcional e pronto para uso de um formulário completo de vendas com busca de produto, recálculo e gravação atômica. |

---

## 🎯 1. Escolhendo o Padrão Ideal

O framework oferece duas abordagens principais para manipulação de subitens:

| Critério | Padrão A: `DataGrid` com `generateHiddenFields` | Padrão B: `TFieldList` Inline |
| :--- | :--- | :--- |
| **Caso de Uso** | Pedidos, Vendas, Orçamentos, Ordens de Serviço. | Telefones, E-mails, Dependentes, Contatos, Anexos. |
| **Complexidade dos Itens** | Alta (muitas colunas, buscas em banco, descontos, subtotais). | Baixa a Média (2 a 4 campos simples por linha). |
| **Interface do Item** | Formulário de inclusão + Grade com botões Editar/Excluir. | Linhas repetíveis inline com botões (+) e (-) nativos. |
| **Edição de Linha** | Clica em "Editar" -> Dados voltam aos campos de entrada. | Edição direta no próprio campo da linha. |
| **Capítulo do Livro** | **Cap. 5.3.5** (`SaleForm`, linhas 2061–2539). | **Cap. 4.5.8** (`TFieldList`, linhas 2272–2412). |

---

## 🏗️ 2. Passo a Passo do Padrão Canônico (DataGrid + Hidden Fields)

### Passo 1: Construção do Cabeçalho e Campos de Entrada

O formulário deve ser criado com `BootstrapFormBuilder`. Declare os campos do cabeçalho mestre e os campos temporários do detalhe seguindo a diretriz de estilo da skill [adianti-form-field-style](../adianti-form-field-style/SKILL.md):

```php
// app/control/cadastros/VendaForm.php
$this->form = new BootstrapFormBuilder('form_Venda');
$this->form->setFormTitle('Pedido de Venda');

// Campos Mestre
$id       = new TEntry('id');
$dt_venda = new TDate('dt_venda');
$cliente  = new TDBUniqueSearch('cliente_id', 'gestaocd', 'Cliente', 'id', 'nome');
$id->setEditable(false);

// Campos de Entrada do Item (Detalhe)
$item_uniqid  = new THidden('item_uniqid'); // Identificador único temporário na grade
$item_id      = new THidden('item_id');     // ID real caso venha do banco
$item_produto = new TDBUniqueSearch('item_produto_id', 'gestaocd', 'Produto', 'id', 'descricao');
$item_qtd     = new TNumeric('item_qtd', 2, ',', '.', true);
$item_preco   = new TNumeric('item_preco', 2, ',', '.', true);

// Busca automática do preço ao mudar o produto (adianti-form)
$item_produto->setChangeAction(new TAction([$this, 'onProductChange']));
```

### Passo 2: Criação da DataGrid com `generateHiddenFields()`

> [!IMPORTANT]
> O método **`generateHiddenFields()`** é obrigatório! Sem ele, os itens presentes na grade não serão postados via HTTP no momento de salvar o formulário principal.

```php
$this->item_list = new BootstrapDatagridWrapper(new TDataGrid);
$this->item_list->setId('items_list');
$this->item_list->setHeight(180);
$this->item_list->makeScrollable();
$this->item_list->generateHiddenFields(); // Habilita postagem vetorial dos itens

// Colunas
$col_uniq  = new TDataGridColumn('uniqid', 'Uniqid', 'center', '5%');
$col_id    = new TDataGridColumn('id', 'ID', 'center', '5%');
$col_prod  = new TDataGridColumn('produto_id', 'Produto', 'left', '40%');
$col_qtd   = new TDataGridColumn('quantidade', 'Qtd', 'center', '15%');
$col_preco = new TDataGridColumn('preco_unitario', 'Preço Unit.', 'right', '20%');
$col_subt  = new TDataGridColumn('={quantidade} * {preco_unitario}', 'Subtotal', 'right', '20%');

// Oculta colunas técnicas internas
$col_uniq->setVisibility(false);
$col_id->setVisibility(false);

// Transformers de moeda (adianti-datagrid)
$col_preco->setTransformer(fn($v) => 'R$ ' . number_format((float)$v, 2, ',', '.'));
$col_subt->setTransformer(fn($v) => 'R$ ' . number_format((float)$v, 2, ',', '.'));

// Ações de Linha
$act_edit = new TDataGridAction([$this, 'onItemEdit']);
$act_edit->setFields(['uniqid', '*']);
$this->item_list->addAction($act_edit, 'Editar', 'fa:edit blue');

$act_del = new TDataGridAction([$this, 'onItemDelete']);
$act_del->setField('uniqid');
$this->item_list->addAction($act_del, 'Excluir', 'fa:trash red');

$this->item_list->createModel();
```

---

## ⚡ 3. Ciclo de Vida da Grade Temporária (Memória de Tela)

Os subitens são gerenciados no lado cliente sem requisições de persistência intermediárias no banco de dados.

### 3.1. Adicionar ou Substituir Item (`onItemAdd`)

Utiliza `TDataGrid::replaceRowById('items_list', $uniqid, $row)`. Se o `$uniqid` já existir na tela, a linha é atualizada; se for novo, ela é inserida:

```php
public function onItemAdd($param)
{
    try {
        $data = $this->form->getData();
        if (empty($data->item_produto_id) || empty($data->item_qtd)) {
            throw new Exception('Preencha produto e quantidade.');
        }

        // Mantém o mesmo uniqid (em caso de edição) ou gera um novo
        $uniqid = !empty($data->item_uniqid) ? $data->item_uniqid : uniqid();

        $grid_data = [
            'uniqid'         => $uniqid,
            'id'             => $data->item_id,
            'produto_id'     => $data->item_produto_id,
            'quantidade'     => (float)str_replace(',', '.', str_replace('.', '', $data->item_qtd)),
            'preco_unitario' => (float)str_replace(',', '.', str_replace('.', '', $data->item_preco))
        ];

        // Insere ou substitui na DataGrid
        $row = $this->item_list->addItem((object)$grid_data);
        $row->id = $uniqid;
        TDataGrid::replaceRowById('items_list', $uniqid, $row);

        // Limpa os campos de entrada do detalhe
        $cleanData = new stdClass;
        $cleanData->item_uniqid     = '';
        $cleanData->item_id         = '';
        $cleanData->item_produto_id = '';
        $cleanData->item_qtd        = '';
        $cleanData->item_preco      = '';
        
        TForm::sendData('form_Venda', $cleanData, false, false);
    } catch (Exception $e) {
        new TMessage('error', $e->getMessage());
    }
}
```

### 3.2. Editar Linha do Item (`onItemEdit`)

Envia os dados da linha clicada de volta para os campos do formulário via `TForm::sendData()`:

```php
public static function onItemEdit($param)
{
    $data = new stdClass;
    $data->item_uniqid     = $param['uniqid'];
    $data->item_id         = $param['id'] ?? '';
    $data->item_produto_id = $param['produto_id'];
    $data->item_qtd        = number_format((float)$param['quantidade'], 2, ',', '.');
    $data->item_preco      = number_format((float)$param['preco_unitario'], 2, ',', '.');

    // sendData sem disparar change/exit actions
    TForm::sendData('form_Venda', $data, false, false);
}
```

### 3.3. Excluir Linha do Item (`onItemDelete`)

Remove a linha da interface instantaneamente com `TDataGrid::removeRowById()`:

```php
public static function onItemDelete($param)
{
    // Limpa campos de detalhe caso o item excluído estivesse em edição
    $cleanData = new stdClass;
    $cleanData->item_uniqid     = '';
    $cleanData->item_id         = '';
    $cleanData->item_produto_id = '';
    $cleanData->item_qtd        = '';
    $cleanData->item_preco      = '';

    TForm::sendData('form_Venda', $cleanData, false, false);
    TDataGrid::removeRowById('items_list', $param['uniqid']);
}
```

---

## 💾 4. Gravação Atômica Transacional (`onSave`)

> [!CAUTION]
> Toda operação de gravação Mestre-Detalhe **DEVE** ocorrer dentro de um bloco transacional `TTransaction::open()` com `TTransaction::rollback()` no `catch`. Se qualquer item falhar, o pedido inteiro deve ser cancelado.

O método oficial de sincronização consiste em:
1. Salvar o cabeçalho mestre (`$venda->store()`).
2. Remover os itens filhos antigos com `VendaItem::where('venda_id', '=', $venda->id)->delete()`.
3. Percorrer os vetores enviados por `generateHiddenFields()` (`$_POST['items_list_produto_id']`), instanciar e salvar cada novo item filho.
4. Consolidar o valor total acumulado no cabeçalho.
5. Fechar a transação com `TTransaction::close()`.

```php
public function onSave()
{
    try {
        TTransaction::open('gestaocd');
        
        $data = $this->form->getData();
        $this->form->validate();

        // 1. Grava mestre
        $venda = new Venda;
        $venda->fromArray((array)$data);
        $venda->store();

        // 2. Deleta itens antigos
        VendaItem::where('venda_id', '=', $venda->id)->delete();

        // 3. Itera sobre os inputs ocultos vetoriais
        $totalVenda = 0;
        if (!empty($_POST['items_list_produto_id'])) {
            foreach ($_POST['items_list_produto_id'] as $k => $produto_id) {
                $item = new VendaItem;
                $item->venda_id       = $venda->id;
                $item->produto_id     = $produto_id;
                $item->quantidade     = (float)$_POST['items_list_quantidade'][$k];
                $item->preco_unitario = (float)$_POST['items_list_preco_unitario'][$k];
                $item->subtotal       = $item->quantidade * $item->preco_unitario;
                $item->store();

                $totalVenda += $item->subtotal;
            }
        }

        // 4. Atualiza total consolidado no cabeçalho
        $venda->valor_total = $totalVenda;
        $venda->store();

        // Atualiza ID na tela para permitir edições subsequentes
        TForm::sendData('form_Venda', (object)['id' => $venda->id]);

        TTransaction::close();
        new TMessage('info', 'Pedido gravado com sucesso!');
    } catch (Exception $e) {
        TTransaction::rollback();
        $this->form->setData($this->form->getData());
        new TMessage('error', $e->getMessage());
    }
}
```

---

## 🔄 5. Carregamento para Edição (`onEdit`)

Ao abrir uma venda existente para edição, carregue o mestre e alimente a DataGrid iterando sobre os itens existentes no banco:

```php
public function onEdit($param)
{
    try {
        if (isset($param['key'])) {
            TTransaction::open('gestaocd');
            $venda = new Venda($param['key']);
            $itens = VendaItem::where('venda_id', '=', $venda->id)->load();

            foreach ($itens as $item) {
                $item->uniqid = uniqid(); // Cria identificador para manipulação na tela
                $row = $this->item_list->addItem($item);
                $row->id = $item->uniqid;
            }

            $this->form->setData($venda);
            TTransaction::close();
        }
    } catch (Exception $e) {
        TTransaction::rollback();
        new TMessage('error', $e->getMessage());
    }
}
```

---

## 🏁 Checklist de Conclusão do Mestre-Detalhe

- [ ] **DataGrid com campos ocultos**: Chamou `$grid->generateHiddenFields()` e definiu um id único com `$grid->setId(...)`?
- [ ] **Controle por `uniqid`**: As linhas da DataGrid usam `uniqid` como identificador de controle para `replaceRowById` e `removeRowById`?
- [ ] **Ações estáticas nos botões**: O botão de adicionar item e botões de cabeçalho possuem parâmetro `['static' => '1']` para evitar recargas completas?
- [ ] **Transação atômica**: A gravação de mestre + itens está envelopada em `TTransaction::open()` com `rollback()` obrigatório no bloco `catch`?
- [ ] **Sincronização de exclusão**: Ao salvar uma edição, os itens antigos são removidos antes da re-inserção dos itens ativos?
- [ ] **Formatação e estilo**: Os campos seguem as diretrizes de [adianti-form-field-style](../adianti-form-field-style/SKILL.md) e os valores monetários estão formatados com `setTransformer` conforme [adianti-datagrid](../adianti-datagrid/SKILL.md)?
