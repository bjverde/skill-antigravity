# Padrões Arquiteturais de Mestre-Detalhe no Adianti Framework 8.7+

Este documento detalha os dois padrões recomendados para telas Mestre-Detalhe no Adianti Framework 8.7+:
1. **Padrão A (Vendas e Pedidos Complexos):** `BootstrapFormBuilder` + `TDataGrid` com `generateHiddenFields()`, `replaceRowById()` e `removeRowById()`.
2. **Padrão B (Subitens Inline Leves):** `BootstrapFormBuilder` + `TFieldList` com botões automáticos de clonagem/remoção de linhas.
3. **Padrão C (Persistência por Composição no Model):** Métodos `addDetail()`, `getDetails()` e exclusão em cascata.

---

## 🏗️ Padrão A: DataGrid Temporária com Campos Ocultos (`generateHiddenFields`)

Este é o padrão canônico do Adianti (Capítulo 5.3.5 — `SaleForm`) para cenários como pedidos, ordens de serviço, notas fiscais e vendas, onde cada item filho possui regras de seleção (ex: busca em banco com `TDBUniqueSearch`), preço automático, descontos e recálculo de totais em tempo real.

### Diagrama de Fluxo do Padrão A

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuário
    participant F as Form Mestre (BootstrapFormBuilder)
    participant G as DataGrid de Itens (generateHiddenFields)
    participant DB as Banco de Dados (TTransaction)

    U->>F: Seleciona Produto
    F->>DB: onProductChange (busca preço)
    DB-->>F: TForm::sendData (preenche preço/qtd)
    U->>F: Clica "Adicionar Item"
    F->>G: addItem() + replaceRowById(uniqid)
    Note over G: Gera inputs hidden vetoriais: items_list_produto_id[], etc.
    U->>F: Clica "Salvar Pedido" (onSave)
    F->>DB: TTransaction::open()
    F->>DB: $venda->store() (salva cabeçalho)
    F->>DB: VendaItem::where('venda_id', '=', $id)->delete()
    loop Para cada item postado ($_POST)
        F->>DB: $item->store()
    end
    F->>DB: $venda->total = $acumulado; $venda->store()
    F->>DB: TTransaction::close()
    DB-->>U: Mensagem de Sucesso
```

### 1. Requisitos Obrigatórios da DataGrid

Para que a DataGrid funcione como repositório temporário de dados na tela do cliente sem salvar no banco prematuramente:

1. **`$grid->generateHiddenFields()`**: Gera automaticamente tags `<input type="hidden" name="{grid_id}_{coluna}[]">` para cada coluna da DataGrid.
2. **`$grid->makeScrollable()` e `$grid->setHeight(180)`**: Mantém a tabela com rolagem vertical caso haja muitos itens.
3. **Coluna de controle `uniqid`**:
   - Cada linha recebe um identificador único temporário gerado por `uniqid()`.
   - Permite que o método `TDataGrid::replaceRowById($grid_id, $uniqid, $row)` saiba se deve **inserir uma nova linha** ou **atualizar a linha existente**.
   - Permite que o método `TDataGrid::removeRowById($grid_id, $uniqid)` remova a linha clicada instantaneamente.
4. **Colunas invisíveis**:
   - Chave primária (`id`) e `uniqid` devem ficar com `setVisibility(false)`.

---

## ⚡ Padrão B: Linhas Dinâmicas Repetíveis com `TFieldList`

O componente `TFieldList` (Capítulo 4.5.8) é a escolha perfeita para cadastros com listas dinâmicas mais simples, como múltiplos telefones, e-mails, endereços, dependentes ou anexos.

### Exemplo com `TFieldList`

```php
use Adianti\Widget\Form\TFieldList;
use Adianti\Widget\Form\TEntry;
use Adianti\Widget\Form\TCombo;

// Cria a lista dinâmica
$fieldList = new TFieldList;
$fieldList->width = '100%';
$fieldList->name  = 'lista_telefones';

// Campos de cada linha repetível
$tipo     = new TCombo('tipo_telefone[]');
$tipo->addItems(['C' => 'Celular', 'F' => 'Fixo', 'W' => 'WhatsApp']);
$tipo->setSize('100%');

$numero   = new TEntry('numero_telefone[]');
$numero->setSize('100%');
$numero->setMask('(99) 99999-9999');

$ramal    = new TEntry('ramal_telefone[]');
$ramal->setSize('100%');

// Adiciona colunas ao FieldList
$fieldList->addField( '<b>Tipo</b>', $tipo, ['width' => '30%'] );
$fieldList->addField( '<b>Número</b>', $numero, ['width' => '50%'] );
$fieldList->addField( '<b>Ramal</b>', $ramal, ['width' => '20%'] );

// Adiciona o container no formulário
$this->form->addFieldList('Telefones', $fieldList);
```

### Salvamento do `TFieldList`

No `onSave()`, os dados chegam como arrays indexados na variável postada:

```php
public function onSave()
{
    try {
        TTransaction::open('gestaocd');
        $data = $this->form->getData();
        
        $pessoa = new Pessoa;
        $pessoa->fromArray((array)$data);
        $pessoa->store();
        
        // Remove telefones antigos
        PessoaTelefone::where('pessoa_id', '=', $pessoa->id)->delete();
        
        // Itera sobre as linhas repetíveis
        if (!empty($_POST['numero_telefone'])) {
            foreach ($_POST['numero_telefone'] as $index => $numero) {
                if (!empty($numero)) {
                    $tel = new PessoaTelefone;
                    $tel->pessoa_id = $pessoa->id;
                    $tel->tipo      = $_POST['tipo_telefone'][$index] ?? 'C';
                    $tel->numero    = $numero;
                    $tel->ramal     = $_POST['ramal_telefone'][$index] ?? '';
                    $tel->store();
                }
            }
        }
        
        TTransaction::close();
    } catch (Exception $e) {
        TTransaction::rollback();
        new TMessage('error', $e->getMessage());
    }
}
```

---

## 📦 Padrão C: Composição de Objetos no Modelo (`addDetail`)

Conforme visto no Capítulo 3.5.2 e na skill `adianti_persistence`, o `TRecord` suporta composição orientada a objetos:

```php
// app/model/Venda.php
class Venda extends TRecord
{
    const TABLENAME  = 'venda';
    const PRIMARYKEY = 'id';
    const IDPOLICY   = 'serial';

    private $itens = [];

    public function addDetail(VendaItem $item)
    {
        $this->itens[] = $item;
    }

    public function getDetails()
    {
        return $this->itens;
    }

    public function store()
    {
        parent::store();
        
        // Grava os detalhes associados
        foreach ($this->itens as $item) {
            $item->venda_id = $this->id;
            $item->store();
        }
    }
}
```

> [!NOTE]
> Em formulários visuais com edição e exclusão de linhas pelo usuário, a abordagem do **Padrão A (exclusão por `where()->delete()` e reinserção dos itens ativos)** é mais robusta e simples de sincronizar com a interface web.
