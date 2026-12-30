set -eu
umask 077
export D=$HOME/Aeye_Research/experiments/P53_integration
export S=$HOME/scamguardian-v2-20261028
export A=$HOME/Aeye_LoRA_GPU_Pilot06/.venv-aeye/bin/python
export PYTHONPATH=$D/service:$D/lib:$HOME/Aeye_Context_Pilot11/deps
export HF_HOME=$D/cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false PYTHONDONTWRITEBYTECODE=1
export XDG_CACHE_HOME=$D/cache TMPDIR=$D/cache CUDA_CACHE_DISABLE=1 HF_HUB_DISABLE_TELEMETRY=1 USE_TF=0 USE_FLAX=0
export SCAMGUARDIAN_INFERENCE_DEVICE=cuda COLUMNS=115 OMP_NUM_THREADS=3
cd "$D/service"
