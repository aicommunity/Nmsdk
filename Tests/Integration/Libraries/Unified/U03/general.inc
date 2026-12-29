// Open, balanced address/time controls. The detector never receives the class,
// window identifier, target time or end-of-sample event.
Pattern twoLines(int a,int b) {
    Pattern p{20000,640,{}};
    for (int j=0;j<2;++j) {
        Line line{j?73:12,Availability::Observed,{}};
        for (int t:{j?60:20,j?b:a,520}) line.events.push_back({t,20,t/20000.});
        p.lines.push_back(line);
    }
    return p;
}

std::vector<int> levels(const Pattern& p,Tick now) {
    std::vector<int> output;
    for (const auto& line:p.lines) {
        int value=0;
        for (auto e:line.events)
            if (e.tick<=now && now<e.tick+e.width) value=1;
        output.push_back(value);
    }
    return output;
}

void live(const std::vector<Pattern>& training,const std::vector<Pattern>& controls) {
    Session s(20000);
    auto dataset=s.add<NDatasetMatrix>("NDatasetMatrix","Source");
    std::vector<Pattern> schedule=training;
    schedule.insert(schedule.end(),controls.begin(),controls.end());
    const int n=static_cast<int>(schedule.size());
    MDMatrix<double> matrix;
    matrix.Assign(3*n,2,0.);
    MDMatrix<int> labels;
    labels.Assign(1,n,0);
    for (int i=0;i<n;++i) {
        // Deliberately identical dataset labels. No connection to the detector.
        labels(0,i)=1;
        for (int j=0;j<2;++j) {
            double prior=0.;
            for (int k=0;k<3;++k) {
                const double time=schedule[i].lines[j].events[k].tick/20000.;
                matrix(3*i+k,j)=time-prior;
                prior=time;
            }
        }
    }
    dataset->NumSamples=n;
    dataset->NumFeatures=2;
    dataset->MaxSpikesPerFeature=3;
    dataset->MatrixData=matrix;
    dataset->MatrixClasses=labels;
    dataset->Delay=100./20000.;
    dataset->AdvanceSampleAfterBurst=true;
    dataset->LoopSamples=false;
    dataset->Iteration=0;
    dataset->StateGeneration=2;
    auto c=s.learner();
    c->InputAddresses=std::vector<int>{12,73};
    s.model->Init();
    std::vector<UEPtr<NPulseGeneratorTransit>> gen;
    for (int i=0;i<2;++i) {
        auto g=dataset->GetComponentL<NPulseGeneratorTransit>("Generator"+std::to_string(i+1),true);
        check(bool(g),"dataset generator");
        g->PulseLength=.001;
        g->FrequencyDeviation=0.;
        int slot=i;
        check(g->Connect(dynamic_pointer_cast<UConnector>(c),"Output","Signals",slot,true),"connect");
        gen.push_back(g);
    }
    s.start();
    const auto marker=s.model->OperationFailureSequence();
    std::vector<Pattern> observed;
    for (const auto& pattern : training) {
        c->BeginRecording();
        for (int t=0;t<640;++t) {
            s.model->Calculate();
            check(!s.model->HasOperationFailureSince(marker) && c->InputError.GetData().empty(),
                  "recording input levels");
            check(c->Detection(0,0)==0.,"detection during recording");
            s.env->IncreaseModelTimeByStep();
        }
        auto p=c->EndRecording();
        check(p.hz==20000 && p.window==640 && p.lines.size()==2,"recording format");
        for (int j=0;j<2;++j) {
            check(p.lines[j].address==pattern.lines[j].address && p.lines[j].events.size()==3,
                  "recorded line");
            for (int k=0;k<3;++k) {
                const auto& edge=p.lines[j].events[k];
                check(edge.tick==pattern.lines[j].events[k].tick && edge.width==20 &&
                      edge.seconds==edge.tick/20000.,"recorded event");
            }
        }
        observed.push_back(std::move(p));
    }
    c->LearnPatterns(observed);
    c->Listen=true;
    std::cout<<"recorded 4 training examples, 24 actual fronts"<<std::endl;
    const auto reference=c->LearnedStructure.GetData();
    for (int pass=0;pass<2;++pass) {
        if (pass) {
            // NDatasetBase::AReset resets its clock, not the current sample.
            dataset->Iteration=int(training.size());
            dataset->StateGeneration=2;
            s.env->GetTime().SetTime(ULongTime(0));
            check(s.model->Reset(),"stream reset");
        }
        int hits=0,active=0;
        for (int t=0;t<640*int(controls.size());++t) {
            s.model->Calculate();
            check(!s.model->HasOperationFailureSince(marker),"stream calculation");
            check(c->InputError.GetData().empty(),"binding "+c->InputError.GetData());
            const auto v=levels(controls[t/640],t%640);
            const auto& input=c->Signals.GetData();
            check(input.size()==2,"live width");
            for (int j=0;j<2;++j) {
                check(gen[j]->Output(0,0)==v[j] && input[j](0,0)==v[j],
                      "delivered level "+std::to_string(t));
                active+=v[j];
            }
            const auto output=c->Detection(0,0);
            check(output==double(t/640%2==0 && t%640==520),"stream decision "+std::to_string(t));
            hits+=int(output);
            s.env->IncreaseModelTimeByStep();
        }
        check(hits==4 && active==960 && c->LearnedStructure.GetData()==reference,"stream totals");
        std::cout<<"live pass "<<pass+1<<" hits "<<hits<<" false 0 levels "<<2*controls.size()*640<<std::endl;
    }
    dataset->Iteration=int(training.size());
    dataset->StateGeneration=2;
    s.env->GetTime().SetTime(ULongTime(0));
    check(s.model->Reset(),"reset before pause");
    for (int t=0;t<640;++t) {
        c->Listen=(t!=100);
        s.model->Calculate();
        check(c->InputError.GetData().empty() && c->Detection(0,0)==0.,"pause must discard partial pattern");
        s.env->IncreaseModelTimeByStep();
    }
    std::cout<<"interrupted presentation rejected"<<std::endl;
}

void general() {
    std::vector<Pattern> train,controls;
    const int cycle[]={120,320,220,420,120};
    for (int i=0;i<4;++i) {
        train.push_back(twoLines(cycle[i],cycle[i+1]));
        controls.push_back(train.back());
        controls.push_back(twoLines(cycle[i+1],cycle[i]));
    }
    {
        Session s(20000);
        auto first=s.learner();
        auto other=s.learner("Independent");
        check(first!=other,"two instances");
        first->LearnPatterns(train);
        other->LearnPatterns({controls[1]});
        s.start();
        const auto record=first->LearnedStructure.GetData();
        const auto second=other->LearnedStructure.GetData();
        check(record!=second,"independent structures");
        for (int shift:{0,37}) {
            first->ResetObservation();
            other->ResetObservation();
            int hits=0;
            for (int i=0;i<8;++i)
                for (int t=0;t<640;++t) {
                    const auto v=levels(controls[i],t-shift);
                    const bool out=first->Observe(v);
                    check(out==(i%2==0 && t==520+shift),"causal detection");
                    check(other->Observe(v)==(i==1 && t==520+shift),"independent detector");
                    hits+=out;
                }
            check(hits==4,"cycle coverage");
            std::cout<<"stream shift "<<shift<<" hits "<<hits<<" false 0"<<std::endl;
        }
        check(first->LearnedStructure.GetData()==record && other->LearnedStructure.GetData()==second,
              "no implicit training");
        USerStorageXML xml;
        check(xml.Create("MultiInputFixture"),"create XML");
        check(first->SaveComponent(&xml,true,ptPubParameter|ptPubState|pgSystem),"save XML");
        check(xml.SelectNode(first->GetName()),"select XML");
        auto restored=dynamic_pointer_cast<Learner>(s.storage->TakeObject("NMultiInputPatternLearner"));
        check(bool(restored),"restore class");
        restored->SetEnvironment(s.env);
        check(restored->LoadComponent(&xml,true),"load XML");
        restored->Init();
        restored->Build();
        restored->Reset();
        check(restored->LearnedStructure.GetData()==record && restored->InputError.GetData().empty(),
              "XML structure");
        for (int t=0;t<640;++t) check(restored->Observe(levels(train[0],t))==(t==520),"XML detection");
        restored->Free();

        first->InputAddresses=std::vector<int>{73,12};
        first->ResetObservation();
        for (int t=0;t<640;++t) {
            auto v=levels(train[0],t);
            std::reverse(v.begin(),v.end());
            check(first->Observe(v)==(t==520),"permuted binding");
        }
        first->InputAddresses=std::vector<int>{12,73};
        rejected([&]{first->Observe({0,0});});
        first->ResetObservation();
        first->InputAddresses=std::vector<int>{12,74};
        rejected([&]{first->Observe({0,0});});
        first->InputAddresses=std::vector<int>{12,73};
        rejected([&]{first->Observe({1});});
        rejected([&]{first->Observe({1,2});});
        auto wrongBinding=train[0];
        wrongBinding.lines[0].address=99;
        rejected([&]{first->LearnPatterns({wrongBinding});});
        rejected([&]{first->Restore(record+" trailing");});
        rejected([&]{first->Restore("U03G 20000 1 5 1 1 0 6");});
        check(first->LearnedStructure.GetData()==record,"atomic restore");
        auto bad=train[0];
        bad.lines[0].availability=Availability::Missing;
        rejected([&]{first->LearnPatterns({bad});});
        bad.lines[0].availability=Availability::Absent;
        rejected([&]{first->LearnPatterns({bad});});
        bad=train[0];
        bad.lines[1].address=12;
        rejected([&]{first->LearnPatterns({bad});});
        bad=train[0];
        bad.lines[0].events[1].tick=40;
        rejected([&]{first->LearnPatterns({bad});});
        bad=train[0];
        bad.lines[0].events[1].tick=39;
        rejected([&]{first->LearnPatterns({bad});});
        bad=train[0];
        bad.lines[0].events[1].tick=41;
        first->LearnPatterns({bad});
        bad.lines[0].events[2].width=121;
        rejected([&]{first->LearnPatterns({bad});});
        std::cout<<"xml, binding, instance and validation checks passed"<<std::endl;
    }
    {
        Session s(20000);
        auto c=s.learner();
        Pattern p{20000,2049,{}};
        int count=0;
        for (int j=0;j<18;++j) {
            Line line{j+100,Availability::Observed,{}};
            if (j%4!=0)
                for (int t=0;t<=j*21;t+=21) {
                    line.events.push_back({t,20,t/20000.});
                    ++count;
                }
            p.lines.push_back(line);
        }
        p.lines.back().events.push_back({2048,1,2048./20000.});
        c->LearnPatterns({p});
        c->ResetObservation();
        for (int t=0;t<2049;++t)
            check(c->Observe(levels(p,t))==(t==2048),"variable input lengths");
        auto extra=p;
        extra.lines[0].events.push_back({100,20,.005});
        c->ResetObservation();
        for (int t=0;t<2049;++t) check(!c->Observe(levels(extra,t)),"extra edge on silent line");
        std::cout<<"unequal lengths, 18 lines, "<<count+1<<" events, silence, first and last tick passed"<<std::endl;
    }
    live(train,controls);
}
