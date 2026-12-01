#!/usr/bin/env python

###############################################################################
# File        : attack/cnn/differ.py
# Author      : kareemahmad
# Created     : 
# Description : Plots difference of traces.
#               See python differ.py -h for usage instructions
###############################################################################


import matplotlib.pyplot as plt
import argparse
import numpy as np

from classes import argparser, Regression

FIGX = 10
FIGY = 6

## Args + DB Info -----------------------------------

argparser.add_argument("dataset1", type=str, help="First Trace Dataset")
argparser.add_argument("trace1",   type=int, help="First Trace Label")
argparser.add_argument("dataset2", type=str, help="Second Trace Dataset")
argparser.add_argument("trace2",   type=int, help="Second Trace Label")
argparser.add_argument("-L", "--labels", nargs="+", default=[])
argparser.add_argument(      "--title", default=None)
argparser.add_argument(      "--dpi", default=None, type=int)
argparser.add_argument(      "--large", dest="dpi", const=300, action="store_const")
argparser.add_argument(      "--save", nargs="?", default=None, const="plot.svg")
argparser.add_argument(      "--noplot", action="store_true", help="Do not do any plotting")
argparser.add_argument(      "--extra", default=[], nargs="+", help="Additional diff pairs")
args = argparser.parse_args()

regression = Regression(args)
regression.load()

## Plot Parameters ----------------------------------

if args.dpi: plt.rcParams['figure.dpi'] = args.dpi
plt.rcParams['figure.autolayout'] = True

## Datasets -----------------------------------------

traces   = [args.trace1, args.trace2]
try:
    datasets = [regression.datasets[args.dataset1], regression.datasets[args.dataset2]]
except KeyError:
    print("Available Datasets:")
    print(*regression.datasets.keys())
    exit(1)

assert (len(args.extra) % 4) == 0, "Additional arguments must be divisible by 4"
for i in range(0, len(args.extra), 4):
    datasets.append(regression.datasets[args.extra[i+0]])
    datasets.append(regression.datasets[args.extra[i+2]])
    traces.append(int(args.extra[i+1]))
    traces.append(int(args.extra[i+3]))

regression.build_datasets(*datasets)

#print(dataset1.builder.dataset.label_dict)
#exit()

fig, ax = plt.subplots(1, figsize=(FIGX, FIGY))

## Main ---------------------------------------------

if args.title:
    ax.set_title(args.title)
else:
    ax.set_title("Differential Power Traces")
ax.set_xlabel("Time (us)")
ax.set_ylabel("Normalized Power")

for i in range(0, len(datasets), 2):
    dataset1 = datasets[i]
    dataset2 = datasets[i+1]

    l1 = traces[i] % 256 if traces[i] != -1 else -1
    i1 = traces[i] // 256
    l2 = traces[i+1] % 256 if traces[i+1] != -1 else -1
    i2 = traces[i+1] // 256
    info1  = dataset1.get_trace(l1, i1)
    trace1, start, stop = info1
    trace2 = dataset2.get_trace(l2, i2).trace

    if len(trace1) != len(trace2):
        print("Traces do not have equal length")
        mlen = min(len(trace1), len(trace2))
        trace1 = trace1[:mlen]
        trace2 = trace2[:mlen]

    power_t1 = trace1.sum() # / dataset1.trace_scale
    power_t2 = trace2.sum() # / dataset2.trace_scale
    n1 = dataset1.name.split(":")[0]
    n2 = dataset2.name.split(":")[0]
    print(f"Power {n1}[{traces[i]}] : {power_t1}")
    print(f"Power {n2}[{traces[i+1]}] : {power_t2}")

    time = np.linspace(start, stop, num=len(trace1))
    if i < len(args.labels):
        label = args.labels[i]
    else:
        label = f"{n1}[{traces[i]}]-{n2}[{traces[i+1] if traces[i+1] != -1 else 'avg'}]"
    ax.plot(time, trace1-trace2, alpha=0.5, linestyle='solid', label=label)

ax.legend()
if args.save: plt.savefig(args.save)
if not args.noplot:
    try:
        plt.show()
    except KeyboardInterrupt:
        print("Exiting")

