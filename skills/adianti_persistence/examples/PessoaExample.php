<?php

/**
 * Exemplo de Modelo Adianti 8 seguindo o padrão completo da skill adianti_persistence.
 */
class PessoaExample extends TRecord
{
    const TABLENAME  = 'pessoa';
    const PRIMARYKEY = 'id';
    const IDPOLICY   = 'serial'; // {max, serial, uuid, uuid7}

    const CREATEDBY  = 'created_by'; // Auditoria automática de usuário que incluiu o registro
    const CREATEDAT  = 'created_at'; // Auditoria automática de data e hora de inclusão do registro
    const UPDATEDBY  = 'updated_by'; // Auditoria automática de usuário que alterou o registro
    const UPDATEDAT  = 'updated_at'; // Auditoria automática de data e hora de alteração do registro
    const DELETEDBY  = 'deleted_by'; // Auditoria automática de usuário que excluiu o registro (softdelete)
    const DELETEDAT  = 'deleted_at'; // Auditoria automática de data e hora de exclusão do registro (softdelete)
    
    const CREATEDIN  = 'system_unit_id'; // Grava TSession::getValue('userunitid') no INSERT
    //const USERBYATT  = 'userid';       // 'userid' (padrão) | 'login' | 'usercustomcode'

    // Propriedades tipadas para cada FK/associação
    private SystemUnit $system_unit;
    private TipoCliente $tipo_cliente;

    /**
     * Constructor method
     */
    public function __construct($id = NULL, $callObjectLoad = TRUE)
    {
        parent::__construct($id, $callObjectLoad);
        parent::addAttribute('tipo_cliente_id');
        parent::addAttribute('nome');
        parent::addAttribute('documento');
        parent::addAttribute('email');
        parent::addAttribute('system_unit_id');
        parent::addAttribute('created_at');
        parent::addAttribute('updated_at');
        parent::addAttribute('deleted_at');
        parent::addAttribute('created_by');
        parent::addAttribute('updated_by');
        parent::addAttribute('deleted_by');
    }

    /**
     * Encapsulamento: validação de e-mail ao atribuir $pessoa->email
     */
    public function set_email($value)
    {
        if (!empty($value) && !filter_var($value, FILTER_VALIDATE_EMAIL)) {
            throw new Exception("E-mail inválido: '{$value}'");
        }
        $this->data['email'] = $value;
    }

    /**
     * RELACIONAMENTO N:1 (Associação) - SystemUnit
     */
    public function set_system_unit(SystemUnit $object)
    {
        $this->system_unit = $object;
        $this->system_unit_id = $object->id;
    }

    public function get_system_unit()
    {
        if (empty($this->system_unit)) {
            $this->system_unit = new SystemUnit($this->system_unit_id);
        }
        return $this->system_unit;
    }

    /**
     * RELACIONAMENTO N:1 (Associação) - TipoCliente
     */
    public function set_tipo_cliente(TipoCliente $object)
    {
        $this->tipo_cliente = $object;
        $this->tipo_cliente_id = $object->id;
    }

    public function get_tipo_cliente()
    {
        if (empty($this->tipo_cliente)) {
            $this->tipo_cliente = new TipoCliente($this->tipo_cliente_id);
        }
        return $this->tipo_cliente;
    }

    /**
     * RELACIONAMENTO 1:N (Coleção Lazy)
     */
    public function getPessoaContatos()
    {
        $criteria = new TCriteria;
        $criteria->add(new TFilter('pessoa_id', '=', $this->id));
        return PessoaContato::getObjects($criteria);
    }

    /**
     * VIRTUAL DATA (_to_string) - Padrão Adianti Builder para DataGrids
     */
    public function set_pessoa_endereco_cidade_to_string($pessoa_endereco_cidade_to_string)
    {
        if (is_array($pessoa_endereco_cidade_to_string)) {
            $values = Cidade::where('id', 'in', $pessoa_endereco_cidade_to_string)->getIndexedArray('nome', 'nome');
            $this->pessoa_endereco_cidade_to_string = implode(', ', $values);
        } else {
            $this->pessoa_endereco_cidade_to_string = $pessoa_endereco_cidade_to_string;
        }

        $this->vdata['pessoa_endereco_cidade_to_string'] = $this->pessoa_endereco_cidade_to_string;
    }

    public function get_pessoa_endereco_cidade_to_string()
    {
        if (!empty($this->pessoa_endereco_cidade_to_string)) {
            return $this->pessoa_endereco_cidade_to_string;
        }

        $values = PessoaEndereco::where('pessoa_id', '=', $this->id)->getIndexedArray('cidade_id', '{cidade->nome}');
        return implode(', ', $values);
    }

    /**
     * Verificação nativa de dependências na exclusão (gera mensagem amigável automática)
     */
    public function delete($id = NULL)
    {
        $id = isset($id) ? $id : $this->id;
        parent::checkDependencies('PessoaEndereco', 'pessoa_id', $id, 'Endereço');
        parent::checkDependencies('VendaCertificado', 'pessoa_id', $id, 'Venda de Certificado');
        parent::delete($id);
    }

    /**
     * HOOK: onBeforeDelete
     * Alternativa para validações de negócio customizadas antes da exclusão.
     */
    public function onBeforeDelete($object)
    {
        if (FinanceiroTitulo::where('pessoa_id', '=', $this->id)->where('status', '=', 'ABERTO')->first()) {
            throw new Exception('Não é possível excluir esta pessoa enquanto houver títulos financeiros em aberto.');
        }
    }

    /**
     * Exemplo de busca filtrada usando Fluent API
     */
    public static function buscarPorDocumento(string $doc)
    {
        return self::where('documento', '=', $doc)->first();
    }
}
