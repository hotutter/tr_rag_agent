import simple_pickle as sp

qas = sp.read_pickle("/root/autodl-tmp/qa_clean.pkl")


def gen_by_simbert():
    from nlpcda import Simbert

    config = {
        'model_path': '/root/autodl-tmp/chinese_simbert_L-12_H-768_A-12',
        'CUDA_VISIBLE_DEVICES': '0,1',
        'max_len': 32,
        'seed': 1
    }
    simbert = Simbert(config=config)
    synonyms = []
    for qa in qas:
        synonym = simbert.replace(sent=qa["query"], create_num=10)
        synonyms.append({"query": qa["query"], "pos": synonym[3:]})

    sp.write_pickle(synonyms, "/root/autodl-tmp/synonyms.pkl")


if __name__ == '__main__':
    gen_by_simbert()
