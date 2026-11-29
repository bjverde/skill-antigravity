# Referência: Campos, Seleções, Mídia e Upload (Adianti 8.7+)

> [!NOTE]
> Referência complementar da skill [adianti-form](../SKILL.md) atualizada para o **Adianti Framework 8.7+**, baseada nas seções **4.5.9, 4.5.14–4.5.17, 4.5.20–4.5.24, 5.3.3** do livro e nas classes reais de `widget/form` e `widget/wrapper` v8.7.

---

## 1. Seleções Estáticas (`4.5.14`, `4.5.17`)

O índice do array passado em `addItems($items)` é o valor enviado no POST; o valor é o texto exibido ao usuário.

```php
$items = ['A' => 'Ativo', 'I' => 'Inativo'];

$radio = new TRadioGroup('status');
$radio->addItems($items);
$radio->setLayout('horizontal');
$radio->setUseButton(); // Estilo botão Bootstrap
$radio->setValue('A');

$combo = new TCombo('tipo');
$combo->addItems($items);
$combo->enableSearch();          // Permite digitar para filtrar opções
$combo->setDefaultOption(false); // 8.7+: remove opção vazia inicial
// $combo->setBooleanMode();     // 8.7+: para combos Sim/Não retornando boolean
$combo->setSize('100%');

// TCheckGroup com Switch Bootstrap e quebra de colunas (8.7+)
$permissoes = new TCheckGroup('permissoes');
$permissoes->addItems(['1' => 'Ler', '2' => 'Gravar', '3' => 'Excluir']);
$permissoes->setLayout('horizontal');
$permissoes->setUseSwitch(true, 'blue'); // Toggle switch moderno
$permissoes->setBreakItems(3);           // Quebra linha a cada 3 itens

// TMultiCombo (seleção múltipla estilo dropdown compacto)
$multi_combo = new TMultiCombo('categorias');
$multi_combo->addItems($items);
$multi_combo->setSize('100%');

// TArrowStep / TDBArrowStep (seletor visual de etapas/fases — 8.7+)
$etapa = new TDBArrowStep('etapa_id', self::$database, 'Etapa', 'id', 'nome', 'ordem');
$etapa->setColorColumn('cor'); // Opcional: cor por registro
$etapa->setHeight(40);
$etapa->setSize('100%');

$multi = new TMultiSearch('tags');
$multi->addItems($items);
$multi->setMinLength(1);
$multi->setMaxSize(3);
$multi->setSize('100%', 70);

// Escala Likert (4.5.17) — seleção única horizontal para pesquisas/avaliações
$likert = new TLikertScale('avaliacao');
$likert->addItems(['1' => 'Discordo totalmente', '2' => 'Discordo', '3' => 'Neutro', '4' => 'Concordo', '5' => 'Concordo totalmente']);
```

---

## 2. Seleções Automáticas de Banco — `TDB*` (`4.5.16`)

Assinatura padrão: `new TDB*(string $name, string $database, string $model, string $key, string $value, ?string $order = null, ?TCriteria $criteria = null)`. *(Exceção: `TDBEntry` não recebe `$key`.)*

| Componente | Pré-carrega tudo? | Quando usar |
| :--- | :---: | :--- |
| `TDBCombo`, `TDBRadioGroup`, `TDBCheckGroup`, `TDBSelect` | **Sim** | Tabelas pequenas/médias (ex: Estados, Categorias, Tipos) |
| `TDBUniqueSearch`, `TDBMultiSearch` | **Não** (AJAX sob digitação) | Tabelas grandes (ex: Cidades, Clientes, Produtos) |
| `TDBSeekButton` (`4.5.20`) | **Não** (janela paginada) | Tabelas muito grandes com busca complexa / múltiplos filtros |

```php
// TDBUniqueSearch com máscara usando relacionamento do TRecord + botão '+' inline
$city_id = new TDBUniqueSearch('city_id', self::$database, 'City', 'id', 'name', 'name');
$city_id->setMinLength(1);
$city_id->setMask('({id}) <b>{name}</b> - {state->name}');
$city_id->setSize('100%');

$btn_new = TButton::create('new_city', ['CityWindow', 'onClear'], '', 'fas:plus-circle green');
$btn_new->class = 'btn btn-default inline-button';
$btn_new->title = 'Nova Cidade';
$city_id->after($btn_new);
$this->form->addField($btn_new);
```

---

## 3. `TDBSeekButton`, `TCheckList` e `TSortList` (`4.5.9`, `4.5.20`, `4.5.24`)

### `TDBSeekButton` (Janela de busca paginada com campo auxiliar)
```php
$criteria = new TCriteria;
$criteria->add(new TFilter('ativo', '=', 'S'));

$customer_id = new TDBSeekButton('customer_id', self::$database, self::$formName, 'Customer', 'name');
$customer_name = new TEntry('customer_name');
$customer_name->setEditable(false);

$customer_id->setCriteria($criteria);
$customer_id->setDisplayMask('{name} - {city->name}');
$customer_id->setDisplayLabel('Cliente');
$customer_id->setAuxiliar($customer_name);
$customer_id->setSize(80);
$customer_name->setSize('calc(100% - 120px)');
```

### `TCheckList` e `TDBCheckList` (8.7+ — Checklist multi-coluna com busca rápida)
```php
// Manual (4.5.9)
$orderlist = new TCheckList('order_list');
$orderlist->addColumn('id',          'ID',        'center', '10%');
$orderlist->addColumn('description', 'Descrição', 'left',   '60%');
$orderlist->addColumn('sale_price',  'Preço',     'right',  '30%');
$orderlist->setHeight(250);
$orderlist->makeScrollable();
$orderlist->enableSearch($input_search, 'id, description');
$orderlist->addItems(Product::allInTransaction(self::$database));

// Automático do banco (Adianti 8.7+): TDBCheckList
$db_checklist = new TDBCheckList('produtos_ids', self::$database, 'Product', 'id', 'description', 'description', $criteria);
$db_checklist->addColumn('id', 'ID', 'center', '15%');
$db_checklist->addColumn('description', 'Descrição', 'left', '85%');
$db_checklist->setHeight(250);
```

### `TSortList` / `TDBSortList` (Arrastar, reordenar e mover entre listas)
```php
$list1 = new TDBSortList('list1', self::$database, 'Customer', 'id', '{name} (#{id})', 'id');
$list1->setSize('100%', 200);

$list2 = new TSortList('list2');
$list2->setSize('100%', 200);

$list1->connectTo($list2);
$list2->connectTo($list1);
```

---

## 4. Campos Ricos, Leitores e Upload com `AdiantiFileSaveTrait` (`4.5.21`–`4.5.23`, `5.3.3`)

### Editor HTML, Leitores de Código e Imagens
```php
// THtmlEditor (4.5.21)
$html = new THtmlEditor('conteudo');
$html->setSize('100%', 200);
$html->setOption('placeholder', 'Digite aqui...');

// Leitores via câmera (4.5.22)
$barcode = new TBarCodeInputReader('barcode');
$barcode->setChangeAction(new TAction([$this, 'onCodeChange']));
$barcode->setSize('100%');

$qrcode = new TQRCodeInputReader('qrcode');
$qrcode->setSize('100%');

// Recorte e captura de imagem (4.5.23)
$cropper = new TImageCropper('foto');
$cropper->setAllowedExtensions(['gif', 'png', 'jpg', 'jpeg']);
$cropper->setSize(300, 150);
$cropper->setCropSize(300, 150);

$capture = new TImageCapture('webcam');
$capture->setAllowedExtensions(['png', 'jpg', 'jpeg']);
$capture->setSize(300, 200);
$capture->setCropSize(300, 200);

// Assinatura digital em canvas (Adianti 8.7+)
$assinatura = new TSignaturePad('assinatura');
$assinatura->setSize('100%', 180);
$assinatura->setDrawSize(400, 180);
$assinatura->setPenStyle('#000000', 2);
$assinatura->enableFileHandling(); // Salva como arquivo (ou use enableBase64())
```

### Upload Simples (`TFile`) e Múltiplo (`TMultiFile`) + `AdiantiFileSaveTrait` (`5.3.3`, 8.7+)
Importe `use Adianti\Base\AdiantiFileSaveTrait;` na classe do formulário:

```php
// __construct()
$photo_path = new TFile('photo_path');
$photo_path->setAllowedExtensions(['gif', 'png', 'jpg', 'jpeg']);
$photo_path->setLimitUploadSize(5); // 8.7+: limite em MB (ou enablePHPFileUploadLimit())
$photo_path->enableFileHandling();
$photo_path->enablePopover();
// $photo_path->setCompleteAction(new TAction([$this, 'onUploadComplete'])); // 8.7+
$photo_path->setSize('100%');

$images = new TMultiFile('images');
$images->setAllowedExtensions(['gif', 'png', 'jpg', 'jpeg']);
$images->enableFileHandling();
$images->enableImageGallery();
$images->enablePopover('Preview', '<img style="max-width:300px" src="download.php?file={file_name}">');
$images->setSize('100%');
```

```php
// No onSave() — após $object->store()
$this->saveFile($object, $data, 'photo_path', 'files/images');
$this->saveFiles($object, $data, 'images', 'files/images', 'ProductImage', 'image', 'product_id');

// No onEdit() — recarregar arquivos múltiplos da tabela relacionada
$object = new Product($param['key']);
$object->images = ProductImage::where('product_id', '=', $param['key'])->getIndexedArray('image');
$this->form->setData($object);
```

> [!TIP]
> `saveFile()` e `saveFiles()` movem o arquivo de `tmp/` para `files/images/<id>/` (evitando colisões de nomes) e atualizam automaticamente o caminho no registro/tabela filha.
