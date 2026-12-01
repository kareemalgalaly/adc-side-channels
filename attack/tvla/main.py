#!/usr/bin/env python

import sys
sys.path.append('../cnn')

import numpy as np
import scipy as sp
import os, random
from classes import argparser, Regression

argparser.add_argument("datasets", type=str, nargs="+", help="Datasets to evaluate")
argparser.add_argument("--bit", type=int, choices=range(8), default=None, help="Evaluate only one ADC bit")
argparser.add_argument("--seed", type=int, default=int.from_bytes(os.urandom(4)), help="Seed to divide traces")
argparser.add_argument("--plot", action="store_true", help="Plot t array")
argparser.add_argument("--threshold", type=float, default=0.001, help="Significance level a for Welsch t-test. Default is 0.001 or 99.9% confidence")
argparser.add_argument("--repeat", type=int, default=1, help="Times to repeat experiment")
argparser.add_argument("--independent", action="store_true", help="Don't pair datasets")

class TVLARegression(Regression):
    def main(self):
        bits = [self.args.bit] if self.args.bit else list(range(8))
        dnms = self.args.datasets

        # Significance Calculation

        z = sp.stats.norm.ppf(1-args.threshold/2)
        c = round((1-args.threshold)*100, 2)
        print(f"INFO: Z-Value = {round(z,5)} ({c}%)")

        if (len(dnms) % 2) or args.independent:
            print("WARN: datasets not paired, evaluating datasets independently")
            eval_f = self.tvla
        else:
            dnms = [(dnms[i], dnms[i+1]) for i in range(0, len(dnms), 2)]
            eval_f = self.full_tvla

        for i in range(args.repeat):
            print("INFO: Seed =", args.seed)
            for bit in bits:
                for dname in dnms:
                    fail = eval_f(dname, bit, z=z)
                    print(f"{dname}[{bit}] : {np.count_nonzero(fail)} / {len(fail)}")
            args.seed += 1

        if args.plot:
            plt.plot((0, len(fail)), (z,z), label=f"z-value ({c}%)")
            plt.legend()
            plt.show()

    def tvla(self, dname, bit, z=4.5):
        random.seed(args.seed)

        # Prepare Dataset

        dataset = self.datasets[dname]
        dataset.build(adc_bitwidth=self.adc_bitwidth)
        bit_dts = dataset.builder.datasets[bit]

        trace_0 = bit_dts.get_by_label(0, index=-1)
        trace_1 = bit_dts.get_by_label(1, index=-1)
        random.shuffle(trace_0)
        random.shuffle(trace_1)
        ntraces = len(trace_0)
        hntrace = ntraces >> 1

        # Get Group A : Fixed Input

        group_A = np.array([trace_0[i][0] for i in range(hntrace)])

        # Get Group B : Random Input

        group_B = np.array([trace_0[i][0] for i in range(hntrace, ntraces)] \
                         + [trace_1[i][0] for i in range(hntrace, len(trace_1))])

        # Compute Statistics

        mean_A = np.mean(group_A, axis=0)
        mean_B = np.mean(group_B, axis=0)
        var_A  = np.var(group_A, axis=0, mean=mean_A)
        var_B  = np.var(group_B, axis=0, mean=mean_B)
        nrmv_A = var_A / len(group_A)
        nrmv_B = var_B / len(group_B)

        # Test Statistic

        # degrees of freedom in these tests are very large (15k - 30k)
        # as d gets larger it approximates a normal distribution
        # at 20 its already pretty close to normal
        # d = np.power(nrmv_A + nrmv_B, 2) / (np.power(nrmv_A/(len(group_A)-1), 2) + np.power(nrmv_B/(len(group_B)-1), 2))
        # print(min(d), max(d))

        t = np.abs(mean_A - mean_B) / np.sqrt(nrmv_A + nrmv_B)
        if args.plot: plt.plot(t, label=f"{dname}[{bit}]", alpha=0.5)
        f = t > z # self.args.threshold 
        # 4.5 is 99.9999% confidence that traces are different and leak info
        
        return f

    def full_tvla(self, dnames, bit, z=4.5):
        fail_1 = self.tvla(dnames[0], bit, z=z)
        fail_2 = self.tvla(dnames[1], bit, z=z)

        fail = fail_1 & fail_2
        return fail


if __name__  == '__main__':
    args = argparser.parse_args()
    if args.plot:
        import matplotlib.pyplot as plt

    regression = TVLARegression(args)
    regression.load()
    regression.main()


