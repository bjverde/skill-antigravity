<?php
use Adianti\Control\TPage;
use Adianti\Control\TAction;
use Adianti\Widget\Form\TLabel;
use Adianti\Widget\Form\TEntry;
use Adianti\Widget\Form\TDate;
use Adianti\Widget\Form\TDBUniqueSearch;
use Adianti\Widget\Form\TDBCombo;
use Adianti\Widget\Form\TRadioGroup;
use Adianti\Widget\Container\TVBox;
use Adianti\Widget\Dialog\TMessage;
use Adianti\Wrapper\BootstrapFormBuilder;
use Adianti\Database\TTransaction;
use Adianti\Database\TRepository;
use Adianti\Database\TCriteria;
use Adianti\Database\TFilter;

/**
 * TabularCustomerReport - Exemplo Completo de Relatório Tabular Multiformato
 * 
 * Demonstra a geração unificada para HTML, PDF (Retrato/Paisagem), XLS e RTF
 * utilizando TTableWriter com estilos, cabeçalhos de página, zebrado e totais.
 */
class TabularCustomerReport extends TPage
{
    private $form;
    private static $database = 'erpcertificadodigital';
    private static $activeRecord = 'Pessoa';

    public function __construct()
    {
        parent::__construct();

        // 1. Cria o formulário de filtros do relatório
        $this->form = new BootstrapFormBuilder('form_Customer_report');
        $this->form->setFormTitle('Relatório de Clientes');

        $nome        = new TEntry('nome');
        $cidade_id   = new TDBUniqueSearch('cidade_id', self::$database, 'Cidade', 'id', 'nome');
        $dt_inicio   = new TDate('dt_inicio');
        $dt_fim      = new TDate('dt_fim');
        $output_type = new TRadioGroup('output_type');

        // Formatação dos campos de data
        $dt_inicio->setMask('dd/mm/yyyy');
        $dt_inicio->setDatabaseMask('yyyy-mm-dd');
        $dt_fim->setMask('dd/mm/yyyy');
        $dt_fim->setDatabaseMask('yyyy-mm-dd');

        $cidade_id->setMinLength(1);
        $cidade_id->setSize('100%');
        $nome->setSize('100%');

        // Opções de formato de saída
        $options = [
            'pdf'  => 'PDF (A4)',
            'html' => 'HTML',
            'xls'  => 'Excel (XLS)',
            'rtf'  => 'Word (RTF)'
        ];
        $output_type->addItems($options);
        $output_type->setValue('pdf');
        $output_type->setLayout('horizontal');
        $output_type->setUseButton();

        // Monta os campos no formulário
        $this->form->addFields([new TLabel('Nome do Cliente')], [$nome]);
        $this->form->addFields([new TLabel('Cidade')], [$cidade_id]);
        $this->form->addFields([new TLabel('Período de Cadastro')], [$dt_inicio, new TLabel('até'), $dt_fim]);
        $this->form->addFields([new TLabel('Formato de Saída')], [$output_type]);

        // Botão para disparar a geração
        $this->form->addAction('Gerar Relatório', new TAction([$this, 'onGenerate']), 'fa:download blue');

        $vbox = new TVBox;
        $vbox->style = 'width: 100%';
        $vbox->add($this->form);

        parent::add($vbox);
    }

    /**
     * Gera o relatório no formato escolhido
     */
    public function onGenerate($param)
    {
        try {
            $data = $this->form->getData();
            $this->form->setData($data);

            TTransaction::open(self::$database);

            $repository = new TRepository(self::$activeRecord);
            $criteria   = new TCriteria;

            // Filtros dinâmicos baseados no preenchimento do formulário
            if (!empty($data->nome)) {
                $criteria->add(new TFilter('nome', 'like', "%{$data->nome}%"));
            }
            if (!empty($data->cidade_id)) {
                $criteria->add(new TFilter('cidade_id', '=', $data->cidade_id));
            }
            if (!empty($data->dt_inicio)) {
                $criteria->add(new TFilter('dt_include', '>=', "{$data->dt_inicio} 00:00:00"));
            }
            if (!empty($data->dt_fim)) {
                $criteria->add(new TFilter('dt_include', '<=', "{$data->dt_fim} 23:59:59"));
            }

            // Ordenação padrão
            $criteria->setProperty('order', 'nome');
            $criteria->setProperty('direction', 'asc');

            $clientes = $repository->load($criteria);

            if ($clientes) {
                // Largura das colunas (proporção ou pixels)
                $widths = [40, 180, 120, 100, 80];
                $format = $data->output_type ?? 'pdf';

                // Instancia o writer correto
                switch ($format) {
                    case 'html':
                        $tr = new TTableWriterHTML($widths);
                        break;
                    case 'xls':
                        $tr = new TTableWriterXLS($widths);
                        break;
                    case 'rtf':
                        $tr = new TTableWriterRTF($widths, 'P', 'A4');
                        break;
                    case 'pdf':
                    default:
                        $tr = new TTableWriterPDF($widths, 'P', 'A4');
                        break;
                }

                // 2. Definição da Paleta de Estilos
                $tr->addStyle('title',   'Helvetica', '10', 'B',  '#ffffff', '#2c3e50'); // Cabeçalho das colunas
                $tr->addStyle('datap',   'Arial',     '9',  '',   '#000000', '#f8f9fa'); // Linha par (zebrado)
                $tr->addStyle('datai',   'Arial',     '9',  '',   '#000000', '#ffffff'); // Linha ímpar
                $tr->addStyle('header',  'Helvetica', '14', 'B',  '#2c3e50', '#eaeded'); // Título do relatório
                $tr->addStyle('footer',  'Helvetica', '8',  'I',  '#7f8c8d', '#f8f9fa'); // Rodapé
                $tr->addStyle('total',   'Helvetica', '9',  'B',  '#000000', '#d5dbdb'); // Totalizador

                // 3. Cabeçalho de Página (repete no topo de cada página em PDF/RTF)
                $tr->setHeaderCallback(function($table) {
                    $table->addRow();
                    $table->addCell('Relatório Geral de Clientes Cadastrados', 'center', 'header', 5);
                    $table->addRow();
                    $table->addCell('Cód.',      'center', 'title');
                    $table->addCell('Nome',      'left',   'title');
                    $table->addCell('E-mail',    'left',   'title');
                    $table->addCell('Telefone',  'center', 'title');
                    $table->addCell('Data Cad.', 'center', 'title');
                });

                // 4. Rodapé de Página (repete na base de cada página em PDF/RTF)
                $tr->setFooterCallback(function($table) {
                    $table->addRow();
                    $dataHora = date('d/m/Y H:i:s');
                    $table->addCell("Emitido em: {$dataHora} - GestorCD ERP", 'right', 'footer', 5);
                });

                // 5. Linhas de Dados com Alternância de Cores
                $colour = false;
                $totalRegistros = 0;

                foreach ($clientes as $cliente) {
                    $style = $colour ? 'datap' : 'datai';

                    $dtFormatada = !empty($cliente->dt_include) ? date('d/m/Y', strtotime($cliente->dt_include)) : '-';

                    $tr->addRow();
                    $tr->addCell($cliente->id,       'center', $style);
                    $tr->addCell($cliente->nome,     'left',   $style);
                    $tr->addCell($cliente->email,    'left',   $style);
                    $tr->addCell($cliente->telefone, 'center', $style);
                    $tr->addCell($dtFormatada,       'center', $style);

                    $colour = !$colour;
                    $totalRegistros++;
                }

                // 6. Linha de Totalização
                $tr->addRow();
                $tr->addCell("Total de Registros: {$totalRegistros}", 'left', 'total', 5);

                // 7. Gravação e Abertura Segura do Arquivo
                $file = "report_clientes_" . uniqid() . ".{$format}";
                $output = "app/output/{$file}";

                $tr->save($output);
                parent::openFile($output);

                new TMessage('info', 'Relatório gerado com sucesso!');
            } else {
                new TMessage('warning', 'Nenhum registro encontrado para os filtros selecionados.');
            }

            TTransaction::close();
        } catch (Exception $e) {
            new TMessage('error', $e->getMessage());
            TTransaction::rollback();
        }
    }
}
