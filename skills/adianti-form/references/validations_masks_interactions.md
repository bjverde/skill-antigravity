# Referência: Máscaras, Validações, Interações Dinâmicas e Mestre-Detalhe (Adianti 8.7+)

> [!NOTE]
> Referência complementar da skill [adianti-form](../SKILL.md) atualizada para o **Adianti Framework 8.7+**, baseada nas seções **4.5.8, 4.5.10–4.5.13, 4.5.18–4.5.19, 5.3.5** do livro e nas classes `TEntry`, `TNumeric`, `TTime`, `TForm` e `TFieldList` v8.7.

---

## 1. Máscaras, `TNumeric`, `TTime` e Recursos de `TEntry` (`4.5.11`, 8.7+)

| Token / Método / Classe | Comportamento | Exemplo |
| :--- | :--- | :--- |
| `9` / `9!` | Dígito numérico fixo / ilimitado | `setMask('99.999-999', true)` *(2º arg `true` remove pontuação no POST)* |
| `S` / `S!` | Letra fixa / ilimitada | `setMask('SSS-9999')` |
| `A` / `A!` | Alfanumérico fixo / ilimitado | `setMask('A!')` |
| `TNumeric` (8.7+) | Input numérico dedicado (`$allowNegative`) | `new TNumeric('valor', 2, ',', '.', true, false, true)` |
| `setNumericMask(...)` | Máscara numérica em `TEntry` | `$valor->setNumericMask(2, ',', '.', true);` |
| `TDate` / `TDateTime` / `TTime` | Conversão automática UI ↔ Banco | `$dt->setMask('dd/mm/yyyy'); $dt->setDatabaseMask('yyyy-mm-dd');` |
| `TEntry::changeMask($form, $field, $mask)` | Troca dinâmica de máscara (ex: CPF ↔ CNPJ, 8.7+) | `TEntry::changeMask(self::$formName, 'documento', '99.999.999/9999-99');` |
| `setInnerIcon` / `setInputType` / `exitOnEnter` | Ícone interno, tipo HTML5 (`email`, `tel`) e Enter = saída (8.7+) | `$email->setInputType('email'); $cep->exitOnEnter();` |
| `forceUpperCase()` / `forceLowerCase()` | Caixa alta / baixa automática | `$sigla->forceUpperCase();` |

---

## 2. Validações Nativas e Validador Customizado (`4.5.12`, `4.5.13`)

Habilite validação instantânea no cliente com `$this->form->setClientValidation(true);` e valide no servidor com `$this->form->validate();` dentro de `try/catch`.

| Validador | Parâmetro extra (3º arg de `addValidation`) |
| :--- | :--- |
| `TRequiredValidator` | — |
| `TNumericValidator` | — |
| `TEmailValidator` | — |
| `TCPFValidator` / `TCNPJValidator` | — |
| `TMinLengthValidator` / `TMaxLengthValidator` | `[3]` / `[20]` |
| `TMinValueValidator` / `TMaxValueValidator` | `[1]` / `[100]` |

```php
$email->addValidation('E-mail', new TRequiredValidator);
$email->addValidation('E-mail', new TEmailValidator);
$idade->addValidation('Idade', new TMinValueValidator, [18]);
```

### Validador Customizado (`app/lib/validator/`)
Estenda `TFieldValidator` e lance `Exception` quando inválido:

```php
class MeuValidador extends TFieldValidator
{
    public function validate($label, $value, $parameters = null)
    {
        if (!empty($value) && strlen($value) < ($parameters[0] ?? 5)) {
            throw new Exception("O campo {$label} é inválido.");
        }
    }
}
```

---

## 3. Interações Dinâmicas e Habilitar/Desabilitar Campos (`4.5.18`, `4.5.19`)

> [!IMPORTANT]
> Métodos vinculados a `setExitAction()` (`TEntry`, `TDate`, `TPassword`, `TText`, `TSpinner`) e `setChangeAction()` (`TCombo`, `TCheckGroup`, `TRadioGroup`, `TUniqueSearch`, `TMultiSearch`, `TSortList`, `TSelect` e seus `TDB*`) **devem ser obrigatoriamente `public static function`**.

```php
// __construct()
$estado_id->setChangeAction(new TAction([$this, 'onChangeEstado']));
$cep->setExitAction(new TAction([$this, 'onExitCep']));

// Callback estático: envia dados ao form e recarrega combo dependente
public static function onChangeEstado($param)
{
    $criteria = TCriteria::create(['state_id' => $param['estado_id'] ?? 0]);
    TDBCombo::reloadFromModel(self::$formName, 'cidade_id', self::$database, 'City', 'id', 'name', 'name', $criteria, true);
    // Ou com array estático: TCombo::reload(self::$formName, 'cidade_id', $options);

    $obj = new stdClass;
    $obj->obs = 'Estado alterado';
    // Assinatura Adianti 8.7+: sendData($form_name, $object, $aggregate = false, $fireEvents = true, $timeout = 0)
    TForm::sendData(self::$formName, $obj, false, false);
}
```

### Habilitar, Desabilitar e Limpar Dinamicamente (`4.5.19`)
Chame sempre na **classe específica do componente** (a implementação JS varia por widget):

```php
TCombo::enableField(self::$formName, 'campo_combo');
TEntry::disableField(self::$formName, 'campo_texto');
TDate::clearField(self::$formName, 'campo_data');
```

---

## 4. Listas de Campos (`TFieldList`) e Mestre-Detalhe (`4.5.8`, `5.3.5`)

### Abordagem A: `TFieldList` (Campos vetoriais simples, `4.5.8`)
Ideal para linhas dinâmicas de contatos, endereços ou itens simples:

```php
$produto = new TDBCombo('produto_id[]', self::$database, 'Product', 'id', 'description');
$produto->setSize('100%');

$qtd = new TEntry('qtd[]');
$qtd->setNumericMask(2, ',', '.', true);
$qtd->setSize('100%');

$this->fieldlist = new TFieldList;
$this->fieldlist->width = '100%';
$this->fieldlist->name  = 'itens_list';
$this->fieldlist->addField('<b>Produto</b>', $produto, ['width' => '70%']);
$this->fieldlist->addField('<b>Qtd</b>',     $qtd,     ['width' => '30%']);
$this->fieldlist->enableSorting();

// Obrigatório registrar os campos vetoriais no formulário
$this->form->addField($produto);
$this->form->addField($qtd);

$this->fieldlist->addHeader();
$this->fieldlist->addDetail(new stdClass);
$this->fieldlist->addCloneAction();
// Recursos úteis no Adianti 8.7+:
// $this->fieldlist->disablePostEmptyRow();
// $this->fieldlist->makeScrollable(250);
// $this->fieldlist->setTotalUpdateAction(new TAction([$this, 'onTotalUpdate']));
// TFieldList::sendData(self::$formName, 'itens_list', $rows); // Preenche dinamicamente via JS

$this->form->addContent([$this->fieldlist]);
```

### Abordagem B: Mestre-Detalhe com `TDataGrid` + `uniqid` (`5.3.5`)
Ideal para pedidos/vendas com validação por item, edição de linha e totalização:
1. Na grid de detalhes, habilite `$this->detail_list->generateHiddenFields();` para que os valores das colunas sejam postados automaticamente como `<grid_id>_<coluna>[]`.
2. Use `uniqid()` como ID da linha (`$row->id = $uniqid`):
   - **Inserir/atualizar linha**: `TDataGrid::replaceRowById('products_list', $uniqid, $row);`
   - **Editar linha**: `TForm::sendData(self::$formName, $data, false, false);` *(sem disparar `change/exit`)*
   - **Remover linha**: `TDataGrid::removeRowById('products_list', $param['uniqid']);`
3. No `onSave()` (use `['static' => '1']` na ação Salvar para não perder a grid):
   - Salve o registro mestre (`$sale->store()`).
   - Remova os filhos anteriores (`SaleItem::where('sale_id', '=', $sale->id)->delete()`).
   - Percorra `$param['products_list_product_id']` recriando cada `SaleItem` com `$item->sale_id = $sale->id`.
   - Envie o ID de volta à tela com `TForm::sendData(self::$formName, (object) ['id' => $sale->id]);`.
