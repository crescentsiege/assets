"""Capture timed starter effects from their compiled bundles and review the encoded sound families."""
from pathlib import Path
import os,sys
import review_a1 as viewer

from review_skill_context import render as effects

if __name__=="__main__":
    group,key=sys.argv[1].split("-",1)
    store=Path(os.environ.get("CS_MEDIA_STORE",viewer.STORE))
    if group=="fx":effects(key,store,os.environ.get("CS_MEDIA_CHANNEL","review-fx-"+key))
    else:
        from review_starter_sounds import review
        review(key,store)
