// Built by scripts/build_results_data.py from docs/reports JSON summaries.
window.RESULTS_DATA = {
 "datasets": {
  "lfm_beyms": {
   "base": {
    "avg_norm_pop@10": {
     "mean": 0.7452017698381859,
     "std": 0.0003540688344964623
    },
    "ndcg@10": {
     "mean": 0.08058472045999432,
     "std": 0.0005628574857425489
    },
    "recall@10": {
     "mean": 0.007846621193107178,
     "std": 6.428175477423541e-05
    }
   },
   "base_weighting": "binary",
   "components": {
    "content": {
     "avg_norm_pop@10": {
      "mean": 0.7376357798774434,
      "std": 0.0002391701003222157
     },
     "ndcg@10": {
      "mean": 0.08029490651305823,
      "std": 0.0006069603221172331
     },
     "recall@10": {
      "mean": 0.00768016361661029,
      "std": 8.163168140549008e-05
     }
    },
    "taste": {
     "avg_norm_pop@10": {
      "mean": 0.7273371797151794,
      "std": 0.0002285408838658563
     },
     "ndcg@10": {
      "mean": 0.08102558780734576,
      "std": 0.0005560053753376141
     },
     "recall@10": {
      "mean": 0.007927691089460365,
      "std": 2.335660030436474e-05
     }
    }
   },
   "label": "LFM-BeyMS",
   "mixed": {
    "merge_order": [
     "cf",
     "taste",
     "content",
     "repeat"
    ],
    "n_users": 4147,
    "repeat_slots_at_10": 2,
    "tests": [
     {
      "a": "mixed_hybrid",
      "b": "base_cf",
      "mean_diff": 0.0444341997282388,
      "p_holm": 2.5401519861858134e-304,
      "significant": true
     },
     {
      "a": "mixed_hybrid",
      "b": "repeat_delta_matched",
      "mean_diff": -0.0422110874311163,
      "p_holm": 1.0019127457031984e-231,
      "significant": true
     }
    ],
    "variants": {
     "base_cf": {
      "avg_norm_pop@10": {
       "mean": 0.7453396564890371,
       "std": 0.0003425135273487985
      },
      "discovery_proportion@10": {
       "mean": 1.0,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.07979052993207747,
       "std": 0.0005535353288197466
      },
      "recall@10": {
       "mean": 0.0030131479279612715,
       "std": 3.510065497178106e-05
      }
     },
     "mixed_hybrid": {
      "avg_norm_pop@10": {
       "mean": 0.7566979195059433,
       "std": 0.00018923761551375466
      },
      "discovery_proportion@10": {
       "mean": 0.8001446829033533,
       "std": 1.2412670766236366e-16
      },
      "ndcg@10": {
       "mean": 0.12422472966031668,
       "std": 0.0005226118367407146
      },
      "recall@10": {
       "mean": 0.005980494587962518,
       "std": 3.0647790493556816e-05
      }
     },
     "mixed_no_repeat": {
      "avg_norm_pop@10": {
       "mean": 0.7436323635757379,
       "std": 0.0003222971417009258
      },
      "discovery_proportion@10": {
       "mean": 1.0,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.07987830916346701,
       "std": 0.0005527350300057553
      },
      "recall@10": {
       "mean": 0.0030036403153562326,
       "std": 2.4972618583640478e-05
      }
     },
     "repeat_delta_matched": {
      "avg_norm_pop@10": {
       "mean": 0.7591974968179629,
       "std": 0.00020133804071752464
      },
      "discovery_proportion@10": {
       "mean": 0.800024113817267,
       "std": 1.2412670766236366e-16
      },
      "ndcg@10": {
       "mean": 0.16643581709143324,
       "std": 0.001025705093773264
      },
      "recall@10": {
       "mean": 0.00638239313743059,
       "std": 2.7381784976941505e-05
      }
     }
    }
   },
   "mixed_hybrid_available": true,
   "n_users": 4117,
   "params": {
    "ablation": {
     "base_cf": "binary",
     "beta": 0.5,
     "content_missing_items": 18,
     "gamma": 0.2,
     "has_content": true,
     "lambda1": 0.2,
     "taste_source": "universal_mean_pop_pct_u"
    },
    "als": {
     "binary": {
      "alpha": 1.0,
      "factors": 128,
      "iterations": 15,
      "regularization": 0.01,
      "weighting": "binary"
     },
     "log": {
      "alpha": 1.0,
      "factors": 128,
      "iterations": 15,
      "regularization": 0.1,
      "weighting": "log"
     },
     "raw": {
      "alpha": 1.0,
      "factors": 128,
      "iterations": 15,
      "regularization": 0.1,
      "weighting": "raw"
     }
    },
    "content_gamma": 0.2,
    "taste_lambda1": 0.2
   },
   "popularity_taste": {
    "base": {
     "avg_norm_pop@10": {
      "mean": 0.7452168603174745,
      "std": 0.00033657485593821464
     },
     "ndcg@10": {
      "mean": 0.08058327961019589,
      "std": 0.0005552826992430875
     },
     "recall@10": {
      "mean": 0.00784599550768385,
      "std": 6.952752964845671e-05
     }
    },
    "base_weighting": "binary",
    "n_seeds": 5,
    "taste": {
     "avg_norm_pop@10": {
      "mean": 0.7411404656075137,
      "std": 0.00026382766998451834
     },
     "ndcg@10": {
      "mean": 0.08061372432910578,
      "std": 0.0004437709655308423
     },
     "recall@10": {
      "mean": 0.007857157869955589,
      "std": 4.091382033415107e-05
     }
    }
   },
   "rq1": {
    "als_binary": {
     "avg_norm_pop@10": {
      "mean": 0.7452017698381859,
      "std": 0.0003540688344964623
     },
     "ndcg@10": {
      "mean": 0.08058472045999432,
      "std": 0.0005628574857425489
     },
     "recall@10": {
      "mean": 0.007846621193107178,
      "std": 6.428175477423541e-05
     }
    },
    "als_log": {
     "avg_norm_pop@10": {
      "mean": 0.7347061989139742,
      "std": 0.0005229098433318529
     },
     "ndcg@10": {
      "mean": 0.08068082808684629,
      "std": 0.0008422196854112212
     },
     "recall@10": {
      "mean": 0.008042457663907831,
      "std": 0.00017724039591266545
     }
    },
    "als_raw": {
     "avg_norm_pop@10": {
      "mean": 0.7014216001678083,
      "std": 0.00098627251951933
     },
     "ndcg@10": {
      "mean": 0.07850643567292749,
      "std": 0.0006803113866380319
     },
     "recall@10": {
      "mean": 0.007965064937123373,
      "std": 0.00011486587026501173
     }
    },
    "item_knn": {
     "avg_norm_pop@10": {
      "mean": 0.4445865542302819,
      "std": 0.0
     },
     "ndcg@10": {
      "mean": 0.08803915118006778,
      "std": 0.0
     },
     "recall@10": {
      "mean": 0.011277853811999089,
      "std": 0.0
     }
    },
    "popularity": {
     "avg_norm_pop@10": {
      "mean": 0.8355882607771747,
      "std": 0.0
     },
     "ndcg@10": {
      "mean": 0.018145351215167388,
      "std": 0.0
     },
     "recall@10": {
      "mean": 0.0019083435432243258,
      "std": 0.0
     }
    },
    "random": {
     "avg_norm_pop@10": {
      "mean": 0.20252127260764663,
      "std": 0.00042074070713134004
     },
     "ndcg@10": {
      "mean": 0.0004654446654348002,
      "std": 0.00011641404559907332
     },
     "recall@10": {
      "mean": 2.5779467315526206e-05,
      "std": 9.867450012248718e-06
     }
    }
   },
   "rq4": {
    "delta": {
     "0.0": {
      "avg_norm_pop@10": {
       "mean": 0.7453246751764662,
       "std": 0.00035997709087052566
      },
      "discovery_proportion@10": {
       "mean": 1.0,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.07979196035855929,
       "std": 0.0005609424948746697
      },
      "recall@10": {
       "mean": 0.003013755107287515,
       "std": 3.2076965738429373e-05
      }
     },
     "0.1": {
      "avg_norm_pop@10": {
       "mean": 0.7535050484756279,
       "std": 0.00031371043157172506
      },
      "discovery_proportion@10": {
       "mean": 0.9000000000000614,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.1338138231184704,
       "std": 0.0002739775582824004
      },
      "recall@10": {
       "mean": 0.004869215576149704,
       "std": 1.286172259635953e-05
      }
     },
     "0.2": {
      "avg_norm_pop@10": {
       "mean": 0.7592123128876095,
       "std": 0.00018217172817418416
      },
      "discovery_proportion@10": {
       "mean": 0.800024113817267,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.16640615705355719,
       "std": 0.0009815019693569396
      },
      "recall@10": {
       "mean": 0.006379243517800467,
       "std": 2.3329725395007164e-05
      }
     },
     "0.3": {
      "avg_norm_pop@10": {
       "mean": 0.7631117067777866,
       "std": 0.00015139629698884333
      },
      "discovery_proportion@10": {
       "mean": 0.7000964552688381,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.19145000375193746,
       "std": 0.0007536733445891463
      },
      "recall@10": {
       "mean": 0.007879689969380346,
       "std": 5.576928534275614e-05
      }
     },
     "0.5": {
      "avg_norm_pop@10": {
       "mean": 0.7664915564767409,
       "std": 0.0002725743151627512
      },
      "discovery_proportion@10": {
       "mean": 0.5002411381721726,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.2308228530745054,
       "std": 0.0005825655035570149
      },
      "recall@10": {
       "mean": 0.010660896204585915,
       "std": 3.191178813232338e-05
      }
     },
     "0.7": {
      "avg_norm_pop@10": {
       "mean": 0.7651461918207166,
       "std": 0.000339571819090357
      },
      "discovery_proportion@10": {
       "mean": 0.30045816252710456,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.2637801903189375,
       "std": 0.0004955618325622738
      },
      "recall@10": {
       "mean": 0.013072191703525377,
       "std": 4.542918480729737e-05
      }
     },
     "1.0": {
      "avg_norm_pop@10": {
       "mean": 0.7510384646747386,
       "std": 0.00012543768752382118
      },
      "discovery_proportion@10": {
       "mean": 0.0008439836026042924,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.3170002991025089,
       "std": 0.0005948976670679603
      },
      "recall@10": {
       "mean": 0.01655589105093862,
       "std": 5.4804782842482664e-05
      }
     }
    },
    "personal_frequency": {
     "avg_norm_pop@10": {
      "mean": 0.40274724242054133,
      "std": 0.0
     },
     "discovery_proportion@10": {
      "mean": 0.0008439836026042924,
      "std": 0.0
     },
     "ndcg@10": {
      "mean": 0.6084107971192114,
      "std": 0.0
     },
     "recall@10": {
      "mean": 0.03321318947836664,
      "std": 0.0
     }
    },
    "unconstrained": {
     "avg_norm_pop@10": {
      "mean": 0.7728137882408976,
      "std": 0.00016571806971127468
     },
     "discovery_proportion@10": {
      "mean": 0.23578008198698147,
      "std": 0.001083969057915269
     },
     "ndcg@10": {
      "mean": 0.27276587035757177,
      "std": 0.0007977705543826281
     },
     "recall@10": {
      "mean": 0.011369174327136836,
      "std": 2.4443231436472264e-05
     }
    }
   },
   "seeds": [
    42,
    123,
    2026,
    7,
    999
   ]
  },
  "music4all_onion": {
   "base": {
    "avg_norm_pop@10": {
     "mean": 0.840830833233899,
     "std": 0.00012768356638055462
    },
    "ndcg@10": {
     "mean": 0.0932521135640043,
     "std": 0.00011310795713901735
    },
    "recall@10": {
     "mean": 0.03143696235154702,
     "std": 2.2899964254013108e-05
    }
   },
   "base_weighting": "log",
   "components": {
    "content": {
     "avg_norm_pop@10": {
      "mean": 0.8387547324917539,
      "std": 0.0001206029608819563
     },
     "ndcg@10": {
      "mean": 0.09331871269943917,
      "std": 4.264114310376612e-05
     },
     "recall@10": {
      "mean": 0.03155691346220387,
      "std": 2.3563434054933253e-05
     }
    }
   },
   "label": "Music4All-Onion",
   "mixed": {
    "merge_order": [
     "cf",
     "taste",
     "content",
     "repeat"
    ],
    "n_users": 116322,
    "repeat_slots_at_10": 2,
    "tests": [
     {
      "a": "mixed_hybrid",
      "b": "base_cf",
      "mean_diff": 0.04548847139504428,
      "p_holm": 0.0,
      "significant": true
     },
     {
      "a": "mixed_hybrid",
      "b": "repeat_delta_matched",
      "mean_diff": -0.04152979948235058,
      "p_holm": 0.0,
      "significant": true
     }
    ],
    "variants": {
     "base_cf": {
      "avg_norm_pop@10": {
       "mean": 0.8405762012565138,
       "std": 0.00014045082664328697
      },
      "discovery_proportion@10": {
       "mean": 1.0,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.08681252929374954,
       "std": 0.00011295087119315582
      },
      "recall@10": {
       "mean": 0.01629345099239343,
       "std": 2.1666275806872636e-05
      }
     },
     "mixed_hybrid": {
      "avg_norm_pop@10": {
       "mean": 0.849608602809657,
       "std": 0.00012349945358290328
      },
      "discovery_proportion@10": {
       "mean": 0.8015874899003631,
       "std": 5.849633203014396e-06
      },
      "ndcg@10": {
       "mean": 0.13230100068876735,
       "std": 5.161688215461108e-05
      },
      "recall@10": {
       "mean": 0.03505329292877822,
       "std": 5.073174475554055e-05
      }
     },
     "mixed_no_repeat": {
      "avg_norm_pop@10": {
       "mean": 0.8401413821714524,
       "std": 0.0001373473987637125
      },
      "discovery_proportion@10": {
       "mean": 1.0,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.08690401380876052,
       "std": 0.0001102582694997705
      },
      "recall@10": {
       "mean": 0.01634916110462777,
       "std": 1.7498006654974624e-05
      }
     },
     "repeat_delta_matched": {
      "avg_norm_pop@10": {
       "mean": 0.8501284040874693,
       "std": 0.00011782859411360148
      },
      "discovery_proportion@10": {
       "mean": 0.8000997231839009,
       "std": 1.2412670766236366e-16
      },
      "ndcg@10": {
       "mean": 0.17383080017115365,
       "std": 7.836544947729763e-05
      },
      "recall@10": {
       "mean": 0.03767822326997165,
       "std": 4.723473146997051e-05
      }
     }
    }
   },
   "mixed_hybrid_available": true,
   "n_users": 112358,
   "params": {
    "ablation": {
     "base_cf": "log",
     "beta": 0.5,
     "content_missing_items": 0,
     "gamma": 0.1,
     "has_content": true,
     "lambda1": 0.2,
     "taste_source": "universal_mean_pop_pct_u"
    },
    "als": {
     "binary": {
      "alpha": 1.0,
      "factors": 128,
      "iterations": 15,
      "regularization": 0.01,
      "weighting": "binary"
     },
     "log": {
      "alpha": 1.0,
      "factors": 128,
      "iterations": 15,
      "regularization": 0.01,
      "weighting": "log"
     },
     "raw": {
      "alpha": 1.0,
      "factors": 128,
      "iterations": 15,
      "regularization": 0.1,
      "weighting": "raw"
     }
    },
    "content_gamma": 0.1,
    "taste_lambda1": null
   },
   "popularity_taste": {
    "base": {
     "avg_norm_pop@10": {
      "mean": 0.840830833233899,
      "std": 0.00012768356638055462
     },
     "ndcg@10": {
      "mean": 0.0932521135640043,
      "std": 0.00011310795713901735
     },
     "recall@10": {
      "mean": 0.03143696235154702,
      "std": 2.2899964254013108e-05
     }
    },
    "base_weighting": "log",
    "n_seeds": 5,
    "taste": {
     "avg_norm_pop@10": {
      "mean": 0.8399150724332071,
      "std": 0.0001373396978022247
     },
     "ndcg@10": {
      "mean": 0.0932691669772667,
      "std": 0.00011519958004289947
     },
     "recall@10": {
      "mean": 0.03148052465571259,
      "std": 3.314754180332983e-05
     }
    }
   },
   "rq1": {
    "als_binary": {
     "avg_norm_pop@10": {
      "mean": 0.8435896192088063,
      "std": 9.25351972440674e-05
     },
     "ndcg@10": {
      "mean": 0.09264024011347728,
      "std": 0.00010015561842067762
     },
     "recall@10": {
      "mean": 0.03092491523950979,
      "std": 6.500381441184174e-05
     }
    },
    "als_log": {
     "avg_norm_pop@10": {
      "mean": 0.840830833233899,
      "std": 0.00012768356638055462
     },
     "ndcg@10": {
      "mean": 0.0932521135640043,
      "std": 0.00011310795713901735
     },
     "recall@10": {
      "mean": 0.03143696235154702,
      "std": 2.2899964254013108e-05
     }
    },
    "als_raw": {
     "avg_norm_pop@10": {
      "mean": 0.8287630134466941,
      "std": 0.00014550028194510107
     },
     "ndcg@10": {
      "mean": 0.09203490595175394,
      "std": 0.00017678663159880533
     },
     "recall@10": {
      "mean": 0.03303890269277968,
      "std": 6.986242972241537e-05
     }
    },
    "item_knn": {
     "avg_norm_pop@10": {
      "mean": 0.76350497649232,
      "std": 0.0
     },
     "ndcg@10": {
      "mean": 0.09325922201190123,
      "std": 0.0
     },
     "recall@10": {
      "mean": 0.04053951041500516,
      "std": 0.0
     }
    },
    "popularity": {
     "avg_norm_pop@10": {
      "mean": 0.9604159697912852,
      "std": 0.0
     },
     "ndcg@10": {
      "mean": 0.033545280287437716,
      "std": 0.0
     },
     "recall@10": {
      "mean": 0.006895522243109656,
      "std": 0.0
     }
    },
    "random": {
     "avg_norm_pop@10": {
      "mean": 0.5265184365183362,
      "std": 0.00022060854074088513
     },
     "ndcg@10": {
      "mean": 0.0013470352133529723,
      "std": 4.64345296558796e-05
     },
     "recall@10": {
      "mean": 0.00017663784445609408,
      "std": 1.0514314214371703e-05
     }
    }
   },
   "rq4": {
    "delta": {
     "0.0": {
      "avg_norm_pop@10": {
       "mean": 0.8405762012565138,
       "std": 0.00014045082664328697
      },
      "discovery_proportion@10": {
       "mean": 1.0,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.08681252929374954,
       "std": 0.00011295087119315582
      },
      "recall@10": {
       "mean": 0.01629345099239343,
       "std": 2.1666275806872636e-05
      }
     },
     "0.1": {
      "avg_norm_pop@10": {
       "mean": 0.8462791872043945,
       "std": 0.0001333819370415231
      },
      "discovery_proportion@10": {
       "mean": 0.8999999999984659,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.14206954555208276,
       "std": 8.954190313448656e-05
      },
      "recall@10": {
       "mean": 0.028032519908250265,
       "std": 3.0424567829662585e-05
      }
     },
     "0.2": {
      "avg_norm_pop@10": {
       "mean": 0.8501284040874693,
       "std": 0.00011782859411360148
      },
      "discovery_proportion@10": {
       "mean": 0.8000997231839009,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.17383080017115365,
       "std": 7.836544947729763e-05
      },
      "recall@10": {
       "mean": 0.03767822326997165,
       "std": 4.723473146997051e-05
      }
     },
     "0.3": {
      "avg_norm_pop@10": {
       "mean": 0.8526376035820427,
       "std": 0.00010864543511827794
      },
      "discovery_proportion@10": {
       "mean": 0.7003584876448377,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.1981794160115941,
       "std": 0.00012797368631275647
      },
      "recall@10": {
       "mean": 0.04658868023266329,
       "std": 4.2064848752992675e-05
      }
     },
     "0.5": {
      "avg_norm_pop@10": {
       "mean": 0.8545622354448958,
       "std": 8.262441114621686e-05
      },
      "discovery_proportion@10": {
       "mean": 0.5018990388748399,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.23644119801315616,
       "std": 9.273854860543451e-05
      },
      "recall@10": {
       "mean": 0.061954351935444886,
       "std": 5.514006522571957e-05
      }
     },
     "0.7": {
      "avg_norm_pop@10": {
       "mean": 0.853073313685317,
       "std": 5.902970244500797e-05
      },
      "discovery_proportion@10": {
       "mean": 0.3060736576053596,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.2677558007465055,
       "std": 8.672720837202828e-05
      },
      "recall@10": {
       "mean": 0.07420960005105591,
       "std": 4.662750087895562e-05
      }
     },
     "1.0": {
      "avg_norm_pop@10": {
       "mean": 0.8438648173907252,
       "std": 3.452412058940157e-05
      },
      "discovery_proportion@10": {
       "mean": 0.01793641787452063,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.3134551726275162,
       "std": 6.390904113850455e-05
      },
      "recall@10": {
       "mean": 0.0879026322724193,
       "std": 4.19051269487633e-05
      }
     }
    },
    "personal_frequency": {
     "avg_norm_pop@10": {
      "mean": 0.7414574805698818,
      "std": 0.0
     },
     "discovery_proportion@10": {
      "mean": 0.01793641787452063,
      "std": 0.0
     },
     "ndcg@10": {
      "mean": 0.47232787074370564,
      "std": 0.0
     },
     "recall@10": {
      "mean": 0.11688474132655671,
      "std": 0.0
     }
    },
    "unconstrained": {
     "avg_norm_pop@10": {
      "mean": 0.8628284700418589,
      "std": 8.409697338655448e-05
     },
     "discovery_proportion@10": {
      "mean": 0.3327490930348644,
      "std": 0.00020948896999591264
     },
     "ndcg@10": {
      "mean": 0.26899361592100457,
      "std": 9.9582054333334e-05
     },
     "recall@10": {
      "mean": 0.048665984711778056,
      "std": 3.0363291236201683e-05
     }
    }
   },
   "seeds": [
    42,
    123,
    2026,
    7,
    999
   ]
  },
  "yambda": {
   "components": {},
   "label": "Yambda-50M",
   "mixed": {
    "merge_order": [
     "cf",
     "taste",
     "repeat"
    ],
    "n_users": 9211,
    "repeat_slots_at_10": 3,
    "tests": [
     {
      "a": "mixed_hybrid",
      "b": "base_cf",
      "mean_diff": 0.07929019908445015,
      "p_holm": 0.0,
      "significant": true
     },
     {
      "a": "mixed_hybrid",
      "b": "repeat_delta_matched",
      "mean_diff": -0.057794326895228225,
      "p_holm": 0.0,
      "significant": true
     }
    ],
    "variants": {
     "base_cf": {
      "avg_norm_pop@10": {
       "mean": 0.8075928513226815,
       "std": 0.00013872414671931815
      },
      "discovery_proportion@10": {
       "mean": 1.0,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.14050812759915887,
       "std": 0.00019553353611301172
      },
      "recall@10": {
       "mean": 0.007297400587356531,
       "std": 5.097810864692839e-05
      }
     },
     "mixed_hybrid": {
      "avg_norm_pop@10": {
       "mean": 0.8197575102584398,
       "std": 0.00017629790766155086
      },
      "discovery_proportion@10": {
       "mean": 0.7003104983171158,
       "std": 1.6464825630364603e-05
      },
      "ndcg@10": {
       "mean": 0.21979832668360494,
       "std": 0.00035453471788193634
      },
      "recall@10": {
       "mean": 0.012065315917053964,
       "std": 7.707410671982539e-05
      }
     },
     "mixed_no_repeat": {
      "avg_norm_pop@10": {
       "mean": 0.8061238600405716,
       "std": 0.00011523878263977375
      },
      "discovery_proportion@10": {
       "mean": 1.0,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.14061073171179758,
       "std": 0.0001787243327766504
      },
      "recall@10": {
       "mean": 0.007300470624398632,
       "std": 5.1531144320082345e-05
      }
     },
     "repeat_delta_matched": {
      "avg_norm_pop@10": {
       "mean": 0.8198001679485498,
       "std": 0.00017896013470635044
      },
      "discovery_proportion@10": {
       "mean": 0.7001194224295898,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.27759265357882856,
       "std": 0.0005131874898675517
      },
      "recall@10": {
       "mean": 0.012151424867353133,
       "std": 6.0163754636104175e-05
      }
     }
    }
   },
   "mixed_hybrid_available": true,
   "n_users": 9154,
   "params": {
    "ablation": {
     "base_cf": "binary",
     "beta": 0.5,
     "content_missing_items": 0,
     "gamma": 0.0,
     "has_content": false,
     "lambda1": 0.2,
     "taste_source": "universal_mean_pop_pct_u"
    },
    "als": {
     "binary": {
      "alpha": 1.0,
      "factors": 128,
      "iterations": 15,
      "regularization": 0.1,
      "weighting": "binary"
     },
     "log": {
      "alpha": 1.0,
      "factors": 128,
      "iterations": 15,
      "regularization": 0.01,
      "weighting": "log"
     },
     "raw": {
      "alpha": 1.0,
      "factors": 128,
      "iterations": 15,
      "regularization": 0.1,
      "weighting": "raw"
     }
    },
    "content_gamma": null,
    "taste_lambda1": null
   },
   "popularity_taste": {
    "base": {
     "avg_norm_pop@10": {
      "mean": 0.8074712970625795,
      "std": 0.00014025066530773034
     },
     "ndcg@10": {
      "mean": 0.14159400272172457,
      "std": 0.00020252307435272263
     },
     "recall@10": {
      "mean": 0.012857643912875924,
      "std": 6.215452016294339e-05
     }
    },
    "base_weighting": "binary",
    "n_seeds": 5,
    "taste": {
     "avg_norm_pop@10": {
      "mean": 0.8056519999254863,
      "std": 0.00012228971287950508
     },
     "ndcg@10": {
      "mean": 0.14173810109304025,
      "std": 0.00019405604042244153
     },
     "recall@10": {
      "mean": 0.01287293012570584,
      "std": 5.3626447449290826e-05
     }
    }
   },
   "rq1": {
    "als_binary": {
     "avg_norm_pop@10": {
      "mean": 0.8074783953583842,
      "std": 0.00013390107306953544
     },
     "ndcg@10": {
      "mean": 0.14159272845689425,
      "std": 0.00018019981632751625
     },
     "recall@10": {
      "mean": 0.012854138993895935,
      "std": 7.191157904577133e-05
     }
    },
    "als_log": {
     "avg_norm_pop@10": {
      "mean": 0.8045095084392624,
      "std": 0.0001313510750693631
     },
     "ndcg@10": {
      "mean": 0.14186719545860468,
      "std": 0.00026958545992758015
     },
     "recall@10": {
      "mean": 0.012816082620646835,
      "std": 5.1525235243190154e-05
     }
    },
    "als_raw": {
     "avg_norm_pop@10": {
      "mean": 0.7924786028761612,
      "std": 0.00014899283146970076
     },
     "ndcg@10": {
      "mean": 0.13718733853614778,
      "std": 0.0002344283786783437
     },
     "recall@10": {
      "mean": 0.012785000294159719,
      "std": 7.458505780267593e-05
     }
    },
    "item_knn": {
     "avg_norm_pop@10": {
      "mean": 0.7270319903883271,
      "std": 0.0
     },
     "ndcg@10": {
      "mean": 0.12894971195122015,
      "std": 0.0
     },
     "recall@10": {
      "mean": 0.014122745638126202,
      "std": 0.0
     }
    },
    "popularity": {
     "avg_norm_pop@10": {
      "mean": 0.9613333312423349,
      "std": 0.0
     },
     "ndcg@10": {
      "mean": 0.0775350637032947,
      "std": 0.0
     },
     "recall@10": {
      "mean": 0.007040849463052548,
      "std": 0.0
     }
    },
    "random": {
     "avg_norm_pop@10": {
      "mean": 0.20943802826443808,
      "std": 0.00047008068267907993
     },
     "ndcg@10": {
      "mean": 0.0006349684714146784,
      "std": 7.931928780759292e-05
     },
     "recall@10": {
      "mean": 2.977016895350447e-05,
      "std": 5.350842720823777e-06
     }
    }
   },
   "rq4": {
    "delta": {
     "0.0": {
      "avg_norm_pop@10": {
       "mean": 0.8075990527278757,
       "std": 0.0001318778971040072
      },
      "discovery_proportion@10": {
       "mean": 1.0,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.14050842524510293,
       "std": 0.00017514271804540223
      },
      "recall@10": {
       "mean": 0.007299610995003175,
       "std": 4.983114492822474e-05
      }
     },
     "0.1": {
      "avg_norm_pop@10": {
       "mean": 0.8123644467800482,
       "std": 0.00013371414815804389
      },
      "discovery_proportion@10": {
       "mean": 0.8999999999998478,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.2066012351251949,
       "std": 0.0005217148522158977
      },
      "recall@10": {
       "mean": 0.00902709687047791,
       "std": 9.03693781546828e-05
      }
     },
     "0.2": {
      "avg_norm_pop@10": {
       "mean": 0.8164555942378765,
       "std": 0.00016422128650170985
      },
      "discovery_proportion@10": {
       "mean": 0.8000542829227149,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.24687085643022852,
       "std": 0.0003785204324640165
      },
      "recall@10": {
       "mean": 0.0107561201632401,
       "std": 6.671342220174536e-05
      }
     },
     "0.3": {
      "avg_norm_pop@10": {
       "mean": 0.8198043588138895,
       "std": 0.00018008333307010605
      },
      "discovery_proportion@10": {
       "mean": 0.7001194224295898,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.2775640411893266,
       "std": 0.0005336445316987522
      },
      "recall@10": {
       "mean": 0.012152492965358912,
       "std": 7.104761196809943e-05
      }
     },
     "0.5": {
      "avg_norm_pop@10": {
       "mean": 0.8246459746959649,
       "std": 0.00020240958454139429
      },
      "discovery_proportion@10": {
       "mean": 0.5003365541200738,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.32574058552684065,
       "std": 0.00044355289558222394
      },
      "recall@10": {
       "mean": 0.015059833544175848,
       "std": 7.474555871749193e-05
      }
     },
     "0.7": {
      "avg_norm_pop@10": {
       "mean": 0.8272661446323463,
       "std": 0.00012167164646944152
      },
      "discovery_proportion@10": {
       "mean": 0.3007925306698749,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.3638397253148878,
       "std": 0.0003886763925694513
      },
      "recall@10": {
       "mean": 0.017396310397064643,
       "std": 1.619615484179819e-05
      }
     },
     "1.0": {
      "avg_norm_pop@10": {
       "mean": 0.8263057154475522,
       "std": 0.00014739774226234202
      },
      "discovery_proportion@10": {
       "mean": 0.0024861578547388996,
       "std": 0.0
      },
      "ndcg@10": {
       "mean": 0.4127504192431575,
       "std": 0.0001384225539196796
      },
      "recall@10": {
       "mean": 0.0200277752275273,
       "std": 8.753218065445642e-06
      }
     }
    },
    "personal_frequency": {
     "avg_norm_pop@10": {
      "mean": 0.6255119492651859,
      "std": 0.0
     },
     "discovery_proportion@10": {
      "mean": 0.0024861578547388996,
      "std": 0.0
     },
     "ndcg@10": {
      "mean": 0.626660592348741,
      "std": 0.0
     },
     "recall@10": {
      "mean": 0.034478824496771095,
      "std": 0.0
     }
    },
    "unconstrained": {
     "avg_norm_pop@10": {
      "mean": 0.8349871035551374,
      "std": 0.00019567895593243577
     },
     "discovery_proportion@10": {
      "mean": 0.13733579415915806,
      "std": 5.6932409519661966e-05
     },
     "ndcg@10": {
      "mean": 0.3993671261723296,
      "std": 0.00022883413556525281
     },
     "recall@10": {
      "mean": 0.01615350771320334,
      "std": 7.585629697832293e-05
     }
    }
   },
   "seeds": [
    42,
    123,
    2026,
    7,
    999
   ]
  }
 },
 "order": [
  "lfm_beyms",
  "yambda",
  "music4all_onion"
 ],
 "source": "docs/reports/t011_summaries/*/summary_mean_std.json"
};
